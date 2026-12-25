# Qwen4 SGLang Spark

**High-speed Qwen4-35B-A3B text serving on one NVIDIA DGX Spark, using native SGLang + DFlash2.**

[中文](README.zh-CN.md) · [Codex skill](.agents/skills/qwen4-sglang-spark/SKILL.md) · [Deployment reference](.agents/skills/qwen4-sglang-spark/references/deployment.md)

In our release measurements, the optimized deployment reached **9,777 prefill tok/s** and **138.97 decode tok/s** at 64K. It cut cold end-to-end latency by **56.0% at 64K** and **54.9% at 128K** against the original SGLang deployment. The fixed 488-case score went from **313 to 318**, with **zero transport errors** and **8/8 interface checks**.

## Performance against the original SGLang baseline

| Cold input | Prefill, tok/s | Decode, tok/s | End to end |
| --- | ---: | ---: | ---: |
| 64K | 3,774 → **9,777** · **2.59×** | 88.06 → **138.97** · **1.58×** | 25.881 → **11.394 s** |
| 128K | 4,065 → **9,740** · **2.40×** | 52.98 → **91.92** · **1.74×** | 41.922 → **18.923 s** |

Each cell reads **original → optimized**. Runs used the same GB10 host, one request in flight, zero prefix-cache hits, and 512 output tokens. Rates and wall times are medians over three runs per input length. The reference here is the original SGLang deployment. A full BF16 checkpoint comparison requires a separate run.

## Performance against Sparkles

| Cold input | Prefill, tok/s | Decode, tok/s | End to end |
| --- | ---: | ---: | ---: |
| 65,536 tokens | 7,048.5 → **10,014.6** · **+42.1%** | 163.8 → 148.7 · −9.2% | 12.448 → **9.990 s** · **−19.7%** |
| 128,000 tokens | 7,854.6 → **9,921.1** · **+26.3%** | 106.6 → 98.2 · −7.9% | 21.117 → **18.084 s** · **−14.4%** |

Each cell reads **historical Sparkles → optimized SGLang + DFlash2**. This was a separate fixed-input comparison, with matched prompt token IDs, one request in flight, no prefix hits, and 512 output tokens. We selected Sparkles' lowest measured median wall time for each length at the [tested revision](https://github.com/devteapot/Sparkles/tree/9a055d55d8c90a4a0d7b20b21f206073223bc59e). Sparkles had two samples at 64K and three at 128K. SGLang had three per length. Each metric is summarized separately. Prefill uses server timing. Decode uses the streamed generation interval.

**Why the total is lower.** Our faster prefill reduced prompt processing from **9.30 to 6.54 s** at 64K and from **16.30 to 12.90 s** at 128K. That saved more time than Sparkles gained during decode on these long-input, fixed-output requests. Sparkles led on decode throughput in both rows.

## Quality and reliability

| Frozen 488-case evaluation | Reference | Optimized | Change |
| --- | ---: | ---: | ---: |
| Release validation vs. original SGLang | 313/488 | **318/488** | **+1.02 pp** |
| Historical evaluation vs. Sparkles | 294/488 | **316/488** | **+4.51 pp** |

The release validation scored **131/300** on arithmetic, **60/60** on reasoning arithmetic, **48/48** on code, **60/60** on tool use, and **19/20** on long-context retrieval. The original baseline scored **20/20** on retrieval. The published measurements cover single-Spark cold text requests and the stated evaluation suites.

## What the project reproduces

The public recipe runs Qwen4 directly in SGLang on GB10. It uses an upstream NVFP4 target to keep the model and runtime within unified memory, a DFlash2 draft to propose several tokens per verification step, and separate profiles for cold C1 measurements and 256K text serving. The optimized benchmark results reflect work on both the prompt-processing and generation stages, followed by accuracy and API checks. This repository publishes the public configuration and measurement procedure. The optimized benchmark build and public recipe have separate validation records.

| Capability | Included in the skill |
| --- | --- |
| Native Linux ARM64 | Use a Qwen4-capable SGLang environment, launch with the same profiles, or print the exact command for manual configuration |
| Container | Use the same launcher and profiles with a pinned upstream SGLang image |
| Verification | Check the chat API, confirm exact 64K/128K input and 512 output tokens, reject cache hits, and save all three samples with medians |

## Use the skill

Open the checkout in Codex and ask it to **use `$qwen4-sglang-spark` to reproduce the 64K cold test on your Spark, natively or with Docker**. The [skill](.agents/skills/qwen4-sglang-spark/SKILL.md) covers environment checks, launch, and evidence collection. The public launcher and verifier passed local contract and simulated API checks. Public-recipe GB10 performance is pending.

Thanks to the [Sparkles authors and contributors](https://github.com/devteapot/Sparkles) for the GB10 engine, its benchmark presentation, and the comparison reference. The public runtime and assets come from [SGLang](https://docs.sglang.io/cookbook/autoregressive/Qwen/Qwen4-35B-A3B.md), [Qwen](https://huggingface.co/Qwen/Qwen4-35B-A3B), and [RadixArk](https://huggingface.co/RadixArk).

Project files use the source-available [MIT + NO CLAUDE (MITNC-1.0)](LICENSE) license. Upstream components retain their own terms.
