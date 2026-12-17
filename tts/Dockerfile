FROM python:3.12-slim-bookworm AS downloader
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY scripts/download-models.py /app/download-models.py
ENTRYPOINT ["python","/app/download-models.py","--output","/models"]

FROM python:3.12-slim-bookworm AS voice
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MODEL_DIR=/models HOME=/tmp
WORKDIR /app
COPY tts/requirements.txt ./requirements.txt
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY tts/app.py ./app.py
USER 10001
EXPOSE 5001
CMD ["gunicorn","--bind","0.0.0.0:5001","--workers","1","--threads","2","--timeout","80","app:app"]
