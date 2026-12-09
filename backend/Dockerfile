FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1 AS dependencies
WORKDIR /build
COPY requirements.in constraints.txt ./
RUN pip install --no-cache-dir --only-binary=:all: --target=/opt/packages -r requirements.in -c constraints.txt && mkdir /model-cache

FROM gcr.io/distroless/python3-debian12:nonroot@sha256:7d1042ce588ab97019fe95c24ffca7bc5a82ccdac572511d5e09bda4435c89c5
ENV PYTHONPATH=/opt/packages:/app HF_HOME=/model-cache PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY --from=dependencies /opt/packages /opt/packages
COPY --chown=65532:65532 --from=dependencies /model-cache /model-cache
COPY . .
USER 65532:65532
ENTRYPOINT ["/usr/bin/python3"]
CMD ["-m","uvicorn","app.main:app","--host","0.0.0.0","--ws-max-size","8192","--ws-max-queue","16","--no-access-log","--no-proxy-headers"]
