"""Start upstream SGLang with a public DGX Spark profile."""

import json
import os
from pathlib import Path
import sys


def main():
    profiles = json.loads(Path(__file__).with_name("profiles.json").read_text(encoding="utf-8"))
    name = os.environ.get("SPARK_PROFILE", "smoke")
    if name not in profiles:
        raise SystemExit(f"Unknown profile {name!r}. Choose from {', '.join(profiles)}.")
    profile = profiles[name]

    target = Path("/models/target")
    draft = Path("/models/draft")
    for directory in (target, draft):
        if not (directory / "config.json").is_file() or not any(directory.glob("*.safetensors")):
            raise SystemExit(f"Missing model assets in {directory}. Run scripts/fetch-models.py.")

    args = [
        sys.executable, "-m", "sglang.launch_server",
        "--model-path", str(target), "--trust-remote-code", "--tp-size", "1",
        "--served-model-name", "qwen4-35b-a3b", "--host", "0.0.0.0", "--port", "8080",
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
        args.append("--disable-radix-cache")
    os.execv(sys.executable, args)


if __name__ == "__main__":
    main()
