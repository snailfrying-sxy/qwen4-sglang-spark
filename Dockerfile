FROM docker.io/lmsysorg/sglang@sha256:ee7b5f2e97a68a122f172f26bbb6bc76f7f3e505999f302059364fd4d44eefaf
LABEL org.opencontainers.image.licenses="LicenseRef-MITNC-1.0"
COPY LICENSE profiles.json /opt/qwen4-spark/
COPY scripts/serve.py /opt/qwen4-spark/scripts/serve.py
ENTRYPOINT ["python3", "/opt/qwen4-spark/scripts/serve.py"]
CMD ["--models-dir", "/models", "--host", "0.0.0.0"]
