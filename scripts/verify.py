"""Check the local API or measure long, uncached requests."""

import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import statistics
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener


PROFILES = json.loads((Path(__file__).resolve().parents[1] / "profiles.json").read_text())
OUTPUT_TOKENS = 512
NO_PROXY = build_opener(ProxyHandler({}))


@contextmanager
def request(base, route, payload=None, timeout=300):
    body = json.dumps(payload).encode() if payload is not None else None
    req = Request(base + route, data=body, headers={"Content-Type": "application/json"})
    try:
        with NO_PROXY.open(req, timeout=timeout) as response:
            yield response
    except HTTPError as error:
        raise ValueError(f"{route} returned HTTP {error.code}") from error


def read_json(base, route, payload=None, timeout=300):
    with request(base, route, payload, timeout) as response:
        body = json.load(response)
        if not isinstance(body, dict) or body.get("error"):
            raise ValueError(f"{route} did not return a successful JSON object")
        return body


def check_chat(base, model, timeout):
    result = read_json(base, "/v1/chat/completions", {
        "model": model,
        "messages": [{"role": "user", "content": "Reply in one short sentence about the ocean."}],
        "temperature": 0,
        "chat_template_kwargs": {"enable_thinking": False},
        "max_tokens": 128,
    }, timeout)
    message = result["choices"][0]["message"]
    if not (message.get("content") or "").strip():
        raise ValueError("Chat response did not include visible assistant text")
    return {"chat": "ok", "completion_tokens": result["usage"]["completion_tokens"]}


def make_tokens(base, model, count, trial, timeout):
    paragraph = (
        "The field journal records cloud cover, water levels and the location of each marker. "
        "Readings are taken before sunrise and again in the afternoon. The observer writes "
        "a short note about changes in the surrounding vegetation.\n"
    )
    text = (
        f"{('Forest', 'River', 'Mountain')[trial - 1]} survey. Continue this fictional field journal in plain English.\n"
        + paragraph * (count // 12 + 1)
    )
    encoded = read_json(base, "/v1/tokenize", {
        "model": model, "prompt": text, "add_special_tokens": False,
    }, timeout)["tokens"]
    if len(encoded) < count:
        raise ValueError(f"Generated only {len(encoded)} of the requested {count} prompt tokens")
    return encoded[:count]


def measure(base, model, tokens, timeout):
    payload = {
        "model": model, "prompt": tokens, "max_tokens": OUTPUT_TOKENS,
        "temperature": 0, "ignore_eos": True, "stream": True,
        "stream_options": {"include_usage": True},
    }
    usage = None
    first_text = None
    finish_time = None
    finish_reason = None
    done = False
    started = time.perf_counter()
    with request(base, "/v1/completions", payload, timeout) as response:
        if response.headers.get_content_type() != "text/event-stream":
            raise ValueError("Expected a streaming completion response")
        for line in response:
            if not line.startswith(b"data:"):
                continue
            received = time.perf_counter()
            data = line[5:].strip()
            if data == b"[DONE]":
                done = True
                break
            event = json.loads(data)
            if event.get("error"):
                raise ValueError("The server reported a streaming error")
            for choice in event.get("choices", []):
                if first_text is None and choice.get("text"):
                    first_text = received
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
            if event.get("usage") is not None:
                usage = event["usage"]
                finish_time = received
    wall = time.perf_counter() - started

    if not done or first_text is None or usage is None or finish_time is None:
        raise ValueError("Incomplete stream, timing, or usage")
    if usage.get("prompt_tokens") != len(tokens):
        raise ValueError(f"Server did not report the requested {len(tokens)} prompt tokens")
    if usage.get("completion_tokens") != OUTPUT_TOKENS or finish_reason != "length":
        raise ValueError(f"Server did not generate exactly {OUTPUT_TOKENS} tokens")
    cached = usage.get("prompt_tokens_details", {}).get("cached_tokens")
    if type(cached) is not int or cached != 0:
        raise ValueError("Server must explicitly report zero cached tokens")
    if finish_time <= first_text:
        raise ValueError("The stream did not yield a measurable generation interval")

    first_text_seconds = first_text - started
    return {
        "cached_tokens": cached,
        "wall_s": wall,
        "first_text_s": first_text_seconds,
        "prompt_tokens_per_first_text_s": len(tokens) / first_text_seconds,
        "output_tokens_per_stream_s": (OUTPUT_TOKENS - 1) / (finish_time - first_text),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["smoke", "cold-64k", "cold-128k"])
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--timeout", type=float, default=300, help="Socket timeout in seconds")
    parser.add_argument("--output", type=Path, help="Optional JSON output")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or args.timeout <= 0:
        parser.error("Choose a port from 1 to 65535 and a positive timeout")

    base = f"http://127.0.0.1:{args.port}"
    try:
        model = read_json(base, "/v1/models", timeout=args.timeout)["data"][0]["id"]
        if args.mode == "smoke":
            report = check_chat(base, model, args.timeout)
        else:
            count = PROFILES[args.mode]["prompt_tokens"]
            samples = []
            for trial in range(1, 4):
                try:
                    tokens = make_tokens(base, model, count, trial, args.timeout)
                    samples.append(measure(base, model, tokens, args.timeout))
                except (ValueError, OSError, KeyError, TypeError) as error:
                    raise ValueError(f"Trial {trial}: {error}") from error
            report = {
                "profile": args.mode,
                "prompt_tokens": count,
                "completion_tokens": OUTPUT_TOKENS,
                "request_concurrency": 1,
                "samples": samples,
                "median": {
                    key: statistics.median(sample[key] for sample in samples)
                    for key in samples[0] if key != "cached_tokens"
                },
            }
        rendered = json.dumps(report, indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(rendered)
    except (ValueError, URLError, OSError, KeyError, IndexError, TypeError) as error:
        parser.exit(1, f"Verification failed: {error}\n")
    print(rendered, end="")


if __name__ == "__main__":
    main()
