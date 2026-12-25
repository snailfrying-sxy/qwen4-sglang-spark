# Reproduce the public profiles

Run from the checkout root on a DGX Spark with Linux ARM64, a GB10 GPU, and a compatible NVIDIA driver. Allow about 70 GiB or more of available disk for the model assets and runtime. The [SGLang Qwen4 cookbook](https://docs.sglang.io/cookbook/autoregressive/Qwen/Qwen4-35B-A3B.md) describes GB10 dependency and checkpoint support.

## Fetch model assets

Use Python 3.11 or newer with venv support.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install 'huggingface_hub>=1,<2'
.venv/bin/python scripts/fetch-models.py
```

The default layout is `models/target`, `models/draft`, and `models/revisions.json`. The fetch script records immutable revisions of the public RadixArk target and draft. To use existing snapshots, put them in the target and draft subdirectories of a directory passed as `--models-dir` and record both revisions.

## Native Linux

Use the Python interpreter from a SGLang environment already built for Linux ARM64/GB10 with Qwen4, FlashInfer, and DFlash block verification support. Prepare that environment using the [upstream native installation guide](https://docs.sglang.io/docs/get-started/install.md) and [Qwen4 cookbook](https://docs.sglang.io/cookbook/autoregressive/Qwen/Qwen4-35B-A3B.md). Confirm that the installed build advertises the required arguments before attempting to load the weights.

```bash
nvidia-smi
python3 -m sglang.launch_server --help
python3 scripts/serve.py --profile smoke --print-command
python3 scripts/serve.py --profile smoke
```

Run these commands in the activated SGLang environment. Use `--print-command` with any profile to obtain the complete launch command, including target and draft paths, memory and concurrency settings, cache mode, and Qwen4 parsers. To use an alternate port, pass the same `--port` to the launcher and verifier. The native launcher binds to loopback by default.

## Docker

This path requires Docker Engine, Compose v2.30 or newer, and NVIDIA Container Toolkit. It uses the same launcher and [profile file](../../../../profiles.json) as the native path.

```bash
docker compose build
docker compose up -d --no-build
docker compose logs -f qwen4
```

Exit the log viewer after the API is listening. The host API binds to loopback. Set `SPARK_PORT` for a different host port, and pass it to the verifier. Use an SSH tunnel if checking from another host. If a service needs to remain running, use a separate Compose project and port and confirm both instances fit in memory.

## Verify and record

```bash
python3 scripts/verify.py smoke
```

After smoke passes, restart with the profile you want. For native use, stop the foreground process with Ctrl+C, then run one of these commands:

```bash
python3 scripts/serve.py --profile cold-64k
python3 scripts/serve.py --profile cold-128k
python3 scripts/serve.py --profile text-256k
```

For Docker, select the same profile via `SPARK_PROFILE`, then wait for the replacement container to be ready:

```bash
SPARK_PROFILE=cold-64k docker compose up -d --no-build
SPARK_PROFILE=cold-128k docker compose up -d --no-build
SPARK_PROFILE=text-256k docker compose up -d --no-build
```

Use the corresponding verifier on each cold profile after startup:

```bash
python3 scripts/verify.py cold-64k --output results/cold-64k.json
python3 scripts/verify.py cold-128k --output results/cold-128k.json
```

64K uses 65,536 input tokens. 128K uses 128,000. Each mode makes three sequential synthetic requests with 512 generated tokens and requires explicit zero-cache usage. The verifier preserves all samples and medians. Keep the model loaded between requests and keep other GPU work out of the benchmark window.

Save the JSON with the Git commit, model revisions, GPU and driver, and exact launch command. Record the SGLang and PyTorch versions for native runs, or `docker image inspect qwen4-sglang-spark:local --format '{{.Id}}'` for container runs. The verifier reports wall time and HTTP stream estimates. Server-side prefill timing needs instrumentation from the runtime. Run your own fixed-suite quality eval for quality claims.

To stop a native service, press Ctrl+C in its terminal. For Compose, run `docker compose down` in its project.
