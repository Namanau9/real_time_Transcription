FROM python:3.11-slim@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34
WORKDIR /app
COPY requirements.in constraints.txt ./
RUN pip install --no-cache-dir -r requirements.in -c constraints.txt && useradd --create-home app && install -d -o app -g app /home/app/.cache
COPY . .
USER app
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--ws-max-size","8192","--ws-max-queue","16","--no-access-log","--no-proxy-headers"]

