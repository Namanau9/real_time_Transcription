FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1 AS dependencies
WORKDIR /build
COPY requirements.in constraints.txt ./
RUN pip install --no-cache-dir --only-binary=:all: --target=/opt/packages -r requirements.in -c constraints.txt && mkdir /model-cache

FROM cgr.dev/chainguard/wolfi-base@sha256:cc7d4006ee760d035bbfb8475cabbed324d2ee400bfce8972742a318608d31fd
RUN apk add --no-cache python-3.11=3.11.18-r2 libstdc++ libgomp ca-certificates
ENV PYTHONPATH=/opt/packages:/app HF_HOME=/model-cache PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY --from=dependencies /opt/packages /opt/packages
COPY --chown=65532:65532 --from=dependencies /model-cache /model-cache
COPY . .
USER 65532:65532
ENTRYPOINT ["/usr/bin/python3.11"]
CMD ["-m","uvicorn","app.main:app","--host","0.0.0.0","--ws-max-size","8192","--ws-max-queue","16","--no-access-log","--no-proxy-headers"]
