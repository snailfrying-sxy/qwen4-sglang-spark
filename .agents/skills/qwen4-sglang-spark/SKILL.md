---
name: qwen4-sglang-spark
description: Deploy Qwen4-35B-A3B on DGX Spark GB10 using native SGLang and DFlash2, verify its local chat endpoint, or measure a cold 64K or 128K request profile.
---

# Qwen4 SGLang Spark

Use the commands in the [README](../../../README.md) from the repository root. Confirm Linux ARM64, an NVIDIA GB10 GPU, and working GPU access from Docker. On a workstation, use the operator's authorized access to a Spark.

1. Fetch the public target and draft models, build the image, and start the smoke profile. Confirm that the server loaded both models and run the chat check before changing profiles.
2. Use text-256k for long-text serving or the matching cold profile for a benchmark. Use a separate Compose project and unused host port when another service needs to stay running. Check available unified memory before running both.
3. For cold tests, run the matching verifier. Report three samples and their median only after the API reports the exact input and output counts and zero cached tokens. Report client timing metrics by the names in the JSON.
4. Record the recipe commit, model revisions, image ID, GPU and driver versions, and validation actually performed. The README's historical comparison describes a separately validated optimized deployment. Report new results from the public recipe separately.
