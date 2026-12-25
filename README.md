# Qwen4 SGLang Spark

[中文](README.zh-CN.md)

A high-speed **Qwen4-35B-A3B** text-serving recipe for one NVIDIA DGX Spark (GB10), using **native SGLang + DFlash2**. In our recorded single-Spark comparison, the optimized deployment cut cold end-to-end latency by **19.7% at 64K** and **14.4% at 128K** against the fastest Sparkles configurations we tested in each group. It scored **316/488 vs. 294/488** on the same fixed evaluation set.

The public checkout provides the ARM64 environment, upstream launch profiles, a Codex skill, and an API verifier. The historical measurements used a separately qualified optimized deployment. The public recipe uses unmodified upstream SGLang and publicly available weights. Its own GB10 results are pending.

## 1. Historical speed, accuracy, and reliability

| Cold input | Historical Sparkles median | Our optimized SGLang + DFlash2 median | Less wall time |
| --- | ---: | ---: | ---: |
| 65,536 tokens | 12.448 s | 9.990 s | 19.7% |
| 128,000 tokens | 21.117 s | 18.084 s | 14.4% |

One DGX Spark per run, one request in flight, zero prefix-cache hits, and 512 output tokens. The optimized deployment used three runs per length. The historical [Sparkles revision](https://github.com/devteapot/Sparkles/tree/9a055d55d8c90a4a0d7b20b21f206073223bc59e) used two runs at 64K and three at 128K. Each row uses the fastest measured Sparkles configuration for its input length from that comparison. The metric is end-to-end wall time.

On the fixed 488-case suite, the matched aggregate scores were **316/488 (64.75%)** for the optimized profile and **294/488 (60.25%)** for the tested Sparkles configurations, a gain of **4.51 percentage points** based on the counts. The optimized run had **zero transport errors**. A separate release validation against the original SGLang baseline reported **318/488 vs. 313/488** and **8/8 interface checks**. The 488-case accuracy suite and the synthetic HTTP benchmark below are different workloads.

These results describe the versions, prompts, and settings we tested. They establish an advantage for this cold long-context workload. Current Sparkles releases, warm caching, and other concurrency or workloads need their own comparison.

## 2. Native SGLang + DFlash2

The container runs SGLang's Qwen4 server directly. The public RadixArk NVFP4 checkpoint is the target model, and the public DFlash2 checkpoint supplies the draft tokens for SGLang to verify. [The upstream Qwen4 cookbook](https://docs.sglang.io/cookbook/autoregressive/Qwen/Qwen4-35B-A3B.md) documents this configuration for GB10.

[Dockerfile](Dockerfile) pins the public SGLang ARM64 image by digest. [compose.yaml](compose.yaml) mounts model assets read-only and binds the API to the host's loopback interface. [profiles.json](profiles.json) supplies the context and request limits:

| Profile | Total context per request | Request slots | Use |
| --- | ---: | ---: | --- |
| `smoke` | 8,192 | 1 | First launch and API check |
| `cold-64k` | 66,560 | 1 | 65,536 input tokens plus output headroom |
| `cold-128k` | 129,024 | 1 | 128,000 input tokens plus output headroom |
| `text-256k` | 262,144 | 3 | Long-text serving |

The slot count is a scheduling limit. Test your workload and unified-memory headroom before relying on three simultaneous requests near the context limit.

## 3. Deploy and verify

On a Linux ARM64 DGX Spark, install a driver compatible with the upstream SGLang image, Docker Engine, Compose v2.30+, NVIDIA Container Toolkit, and Python 3.11+ with venv support. Allow at least 70 GiB of free disk for the image and assets.

```bash
git clone https://github.com/snailfrying-sxy/qwen4-sglang-spark.git
cd qwen4-sglang-spark
nvidia-smi
docker compose version
python3 -m venv .venv
.venv/bin/python -m pip install 'huggingface_hub>=1,<2'
.venv/bin/python scripts/fetch-models.py
docker compose build
docker compose up -d --no-build
docker compose logs -f qwen4
```

Once SGLang is listening, exit the log viewer with Ctrl+C and run:

```bash
python3 scripts/verify.py smoke
```

For each cold profile, wait for the new service to be ready after switching:

```bash
SPARK_PROFILE=cold-64k docker compose up -d --no-build
python3 scripts/verify.py cold-64k --output results/cold-64k.json

SPARK_PROFILE=cold-128k docker compose up -d --no-build
python3 scripts/verify.py cold-128k --output results/cold-128k.json
docker compose down
```

The verifier uses synthetic inputs and the server tokenizer. It requires exactly the requested input length, exactly 512 generated tokens, explicit zero cached tokens, and a complete SSE stream. It records three samples and their medians. First visible text and stream rates are client measurements. First-text throughput includes network and serving overhead, and the output rate ends at the final usage event. Preserve the image ID, `models/revisions.json`, the selected profile, and GPU and driver versions with the resulting JSON.

For long-text serving, run `SPARK_PROFILE=text-256k docker compose up -d --no-build`. To keep an existing service running, select a separate Compose project, set an unused `SPARK_PORT`, and check memory headroom. To reach the loopback API from another computer, use an SSH tunnel.

## 4. Acknowledgments and license

Thank you to the [Sparkles authors and contributors](https://github.com/devteapot/Sparkles). Their GB10 engine, public deployment documentation, and benchmark reporting gave this project a useful comparison and documentation reference. Thanks also to [SGLang](https://github.com/sgl-project/sglang), [Qwen](https://github.com/QwenLM), and RadixArk for the public runtime and model assets.

Original files in this repository use the source-available [MIT + NO CLAUDE License (MITNC-1.0)](LICENSE). See Section 2 for the excluded parties and uses. Each upstream component retains its own terms.

- [Public SGLang image](https://hub.docker.com/r/lmsysorg/sglang)
- [Qwen4-35B-A3B NVFP4 target](https://huggingface.co/RadixArk/Qwen4-35B-A3B-NVFP4)
- [DFlash2 draft](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2)
- [Frozen MITNC-1.0 text](https://github.com/the-shop/mitnc/blob/v1.1/versions/MITNC-1.0/LICENSE)

## Start with Codex

Open the repository in Codex. The [`$qwen4-sglang-spark` skill](.agents/skills/qwen4-sglang-spark/SKILL.md) can guide you through enabling the public runtime, checking the short chat endpoint, and recording your first cold result:

> Use $qwen4-sglang-spark to start the smoke profile on my DGX Spark, verify the chat API, then run the cold 64K benchmark and save its JSON.

This release has been checked against the documented configuration and a simulated API. Run the skill on a GB10 to measure the public recipe on your host.
