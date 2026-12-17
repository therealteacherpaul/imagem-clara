FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS downloader
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY scripts/download-models.py /app/download-models.py
ENTRYPOINT ["python","/app/download-models.py","--output","/models"]

FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS voice
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MODEL_DIR=/models HOME=/tmp
WORKDIR /app
COPY tts/requirements.txt ./requirements.txt
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY tts/app.py ./app.py
USER 10001
EXPOSE 5001
CMD ["gunicorn","--bind","0.0.0.0:5001","--workers","1","--threads","2","--timeout","80","app:app"]
