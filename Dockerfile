# Cloud image for Med Finder (Render, or any Docker host). The laptop does not use this.
# The database is NOT in the image: deploy/start_cloud.sh downloads it at start from a
# private Hugging Face dataset (MEDFINDER_DB_REPO + HF_TOKEN secrets). See deploy/README.md.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr \
 && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 user
WORKDIR /app
COPY requirements.txt deploy/requirements-cloud.txt /tmp/req/
RUN pip install --no-cache-dir -r /tmp/req/requirements.txt -r /tmp/req/requirements-cloud.txt
COPY . /app
RUN mkdir -p database uploads models reports && chown -R user:user /app

USER user
ENV PYTHONUNBUFFERED=1 \
    PORT=10000 \
    HF_HOME=/home/user/.cache/huggingface \
    MEDFINDER_LIVE_PRICES=0

EXPOSE 10000
CMD ["sh", "deploy/start_cloud.sh"]
