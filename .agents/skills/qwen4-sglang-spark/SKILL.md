---
name: qwen4-sglang-spark
description: Reproduce the public Qwen4-35B-A3B SGLang + DFlash2 configuration on DGX Spark GB10, with or without Docker. Use for inspecting launch flags, serving text, and running smoke or cold 64K and 128K API measurements.
---

# Qwen4 SGLang Spark

Work from the cloned repository root. Confirm the target is Linux ARM64 with an NVIDIA GB10 GPU and a compatible driver. If working from a workstation, use the operator's authorized connection. On a new host, confirm storage and access to the public model repositories before downloading.

1. Use the operator's existing Qwen4-capable SGLang environment for a native launch, or the pinned upstream image if they prefer Docker. Follow [Deployment](references/deployment.md) for both paths. The native launcher can print a complete shell command for manual use.
2. Start the smoke profile. Wait for SGLang to load the target and DFlash2 draft, then verify that the chat API returns visible text. Switch profiles only after the smoke check.
3. For cold measurements, use the matching profile and verifier. Require three complete streams, the exact token counts, and explicit zero cached tokens. Save the JSON with model revisions, the recipe commit, runtime version or image ID, GPU and driver versions, and the launch command.
4. Report what actually ran. Client timing estimates from the public verifier and server Prefill measurements from the README use different definitions. A pure BF16 checkpoint or current Sparkles release needs its own measured run for comparison.
