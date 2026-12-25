"""Launch native SGLang on DGX Spark using the public profiles."""

import argparse
import json
import os
from pathlib import Path
import shlex
import sys


ROOT = Path(__file__).resolve().parents[1]
PROFILES = json.loads((ROOT / "profiles.json").read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=PROFILES)
    parser.add_argument("--models-dir", type=Path, default=ROOT / "models")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--print-command", action="store_true", help="Show the launch command without starting the server")
    args = parser.parse_args()
    name = args.profile or os.environ.get("SPARK_PROFILE", "smoke")
    if name not in PROFILES:
        parser.error(f"unknown profile {name!r}; choose from {', '.join(PROFILES)}")
    if not 1 <= args.port <= 65535:
        parser.error("choose a port from 1 to 65535")
    profile = PROFILES[name]

    models = args.models_dir.resolve()
    target = models / "target"
    draft = models / "draft"
    if not args.print_command:
        for directory in (target, draft):
            if not (directory / "config.json").is_file() or not any(directory.glob("*.safetensors")):
                parser.error(f"missing model assets in {directory}; run scripts/fetch-models.py")

    command = [
        sys.executable, "-m", "sglang.launch_server",
        "--model-path", str(target), "--trust-remote-code", "--tp-size", "1",
        "--served-model-name", "qwen4-35b-a3b", "--host", args.host, "--port", str(args.port),
        "--context-length", str(profile["context_tokens"]),
        "--max-running-requests", str(profile["max_concurrent"]),
        "--cuda-graph-max-bs-decode", str(profile["max_concurrent"]),
        "--mem-fraction-static", "0.65", "--kv-cache-dtype", "bf16",
        "--chunked-prefill-size", "8192", "--no-ple-offload-embedding",
        "--qsa-indexer-dtype", "fp8_e4m3",
        "--linear-attn-prefill-backend", "flashinfer",
        "--linear-attn-decode-backend", "flashinfer",
        "--mamba-ssm-dtype", "bfloat16",
        "--reasoning-parser", "qwen4", "--tool-call-parser", "qwen4",
        "--speculative-algorithm", "DFLASH", "--speculative-draft-model-path", str(draft),
        "--speculative-dflash-block-size", "8", "--speculative-draft-kv-cache-dtype", "bf16",
        "--speculative-use-block-verification", "--enable-cache-report",
    ]
    if "prompt_tokens" in profile:
        command.append("--disable-radix-cache")
    if args.print_command:
        print(shlex.join(command))
    else:
        os.execv(sys.executable, command)


if __name__ == "__main__":
    main()
