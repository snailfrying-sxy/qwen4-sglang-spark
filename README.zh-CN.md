# Qwen4 SGLang Spark

[English](README.md)

面向单台 NVIDIA DGX Spark（GB10）的 **Qwen4-35B-A3B 高速文本服务配置**，采用 **原生 SGLang + DFlash2**。在我们的历史单机对照中，优化版比各档实测最快的 Sparkles 配置少用 **19.7%（64K）** 和 **14.4%（128K）** 的端到端时间，同一套冻结题集得分 **316/488 对 294/488**。

本仓库提供 ARM64 部署环境、上游启动配置、Codex 技能和 API 验收脚本。历史成绩来自另行完成验收的优化版。公开配方使用未修改的上游 SGLang 和公开权重，其 GB10 成绩有待实机测量。

## 一、历史速度、准确率与可靠性

| 冷请求输入 | 历史 Sparkles 中位耗时 | 我们优化后的 SGLang + DFlash2 中位耗时 | 耗时下降 |
| --- | ---: | ---: | ---: |
| 65,536 token | 12.448 秒 | 9.990 秒 | 19.7% |
| 128,000 token | 21.117 秒 | 18.084 秒 | 14.4% |

每组使用单台 DGX Spark，每次并发 1 路、前缀缓存命中为零、生成 512 个 token。优化版每档 3 次。[历史 Sparkles 版本](https://github.com/devteapot/Sparkles/tree/9a055d55d8c90a4a0d7b20b21f206073223bc59e) 在 64K 跑了 2 次、128K 跑了 3 次。表中每档选用当时该输入长度实测最快的 Sparkles 配置，比较指标是端到端耗时。

同一套冻结的 488 题中，优化版为 **316/488（64.75%）**，当时测试的 Sparkles 配置为 **294/488（60.25%）**，按题数计算提高 **4.51 个百分点**。优化版全程 **传输错误 0 次**。另一次发布验收中，优化版相对原始 SGLang 基座为 **318/488 对 313/488**，并通过 **8/8 接口检查**。488 题准确率评测与下方的合成 HTTP 测速使用不同工作负载。

这些结果对应当时测试的版本、提示词与配置，说明优化版在这组冷缓存长文本请求上的优势。新版 Sparkles、热缓存和其他并发场景需要另行对照。

## 二、原生 SGLang + DFlash2

容器直接运行 SGLang 的 Qwen4 服务。公开的 RadixArk NVFP4 权重充当目标模型，公开的 DFlash2 草稿模型提供候选 token，由 SGLang 验证。GB10 通用参数可查阅 [SGLang 的 Qwen4 部署指南](https://docs.sglang.io/cookbook/autoregressive/Qwen/Qwen4-35B-A3B.md)。

[Dockerfile](Dockerfile) 通过 digest 固定公开的 SGLang ARM64 镜像。[compose.yaml](compose.yaml) 只读挂载模型文件，并将 API 绑定到主机回环地址。[profiles.json](profiles.json) 定义上下文和并发：

| 配置 | 每请求总上下文 | 并发槽位 | 用途 |
| --- | ---: | ---: | --- |
| `smoke` | 8,192 | 1 | 首次启动和 API 检查 |
| `cold-64k` | 66,560 | 1 | 65,536 输入 token，预留输出空间 |
| `cold-128k` | 129,024 | 1 | 128,000 输入 token，预留输出空间 |
| `text-256k` | 262,144 | 3 | 长文本服务 |

并发槽位是调度上限。三路请求同时接近上下文上限时，请用实际负载验证统一内存余量。

## 三、部署和验收

在 Linux ARM64 DGX Spark 上准备兼容上游镜像的 NVIDIA 驱动、Docker Engine、Compose v2.30+、NVIDIA Container Toolkit 和支持 venv 的 Python 3.11+。为镜像和模型预留至少 70 GiB 磁盘空间。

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

看到 SGLang 开始监听后，按 Ctrl+C 退出日志查看，再检查对话：

```bash
python3 scripts/verify.py smoke
```

切换冷测配置后，等新容器就绪再执行验证：

```bash
SPARK_PROFILE=cold-64k docker compose up -d --no-build
python3 scripts/verify.py cold-64k --output results/cold-64k.json

SPARK_PROFILE=cold-128k docker compose up -d --no-build
python3 scripts/verify.py cold-128k --output results/cold-128k.json
docker compose down
```

验收脚本使用合成文本和服务端 tokenizer。它检查输入长度、512 个实际输出 token、显式的零缓存命中以及完整的 SSE 响应。每档保留 3 次样本和中位数。首段可见文本耗时和流式吞吐由客户端测量，前者包含网络与服务开销，后者以最终用量事件作为结束点。请和 JSON 一起保存镜像 ID、`models/revisions.json`、配置、GPU 和驱动版本。

长文本服务使用 `SPARK_PROFILE=text-256k docker compose up -d --no-build`。如需保留已有服务，另设 Compose 项目和空闲的 `SPARK_PORT`，并核对内存。其他机器可通过 SSH 隧道访问本机 API。

## 四、致谢与许可

感谢 [Sparkles](https://github.com/devteapot/Sparkles) 的作者及贡献者。他们公开的 GB10 推理引擎、部署说明与测量方法为本项目提供了对照和文档参考。也感谢 [SGLang](https://github.com/sgl-project/sglang)、[Qwen](https://github.com/QwenLM) 与 RadixArk 提供公开运行时和模型。

仓库自编内容采用 [MIT + NO CLAUDE（MITNC-1.0）源码公开许可证](LICENSE)，第 2 条定义排除对象与用途。上游依赖各自适用其原有条款。

- [SGLang 公开镜像](https://hub.docker.com/r/lmsysorg/sglang)
- [Qwen4-35B-A3B NVFP4 目标模型](https://huggingface.co/RadixArk/Qwen4-35B-A3B-NVFP4)
- [DFlash2 草稿模型](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2)
- [MITNC-1.0 冻结原文](https://github.com/the-shop/mitnc/blob/v1.1/versions/MITNC-1.0/LICENSE)

## 从 Codex 开始

在仓库中打开 Codex，通过 [`$qwen4-sglang-spark` 技能](.agents/skills/qwen4-sglang-spark/SKILL.md) 启动公开运行时、验证 API 并记录冷测结果：

> 使用 $qwen4-sglang-spark 在我的 DGX Spark 上启动 smoke 配置并验证对话 API，然后跑 64K 冷测并保存 JSON。

本次发布已完成配置与模拟 API 检查。请在 GB10 上运行技能，得到你自己机器上的实测结果。
