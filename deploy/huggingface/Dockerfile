# Hugging Face Docker Space for Med Finder.
# Copy this file and README.md into the Space repo. The Space builds the app straight
# from the public GitHub repo, so the Space itself holds no code, data or keys.
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends git tesseract-ocr \
 && rm -rf /var/lib/apt/lists/*

# Spaces run the container as uid 1000.
RUN useradd -m -u 1000 user
WORKDIR /app

# Pin a branch, tag or commit here; change it and "Factory rebuild" to update the site.
ARG MEDFINDER_REF=claude/project-thread-wk24ga
RUN git clone --depth 1 --branch "$MEDFINDER_REF" https://github.com/RudraPatil04/Med_finder.git /app \
 && pip install --no-cache-dir -r requirements.txt -r deploy/requirements-cloud.txt \
 && mkdir -p database uploads models reports \
 && chown -R user:user /app

USER user
ENV PYTHONUNBUFFERED=1 \
    PORT=7860 \
    HF_HOME=/home/user/.cache/huggingface \
    MEDFINDER_LIVE_PRICES=0

EXPOSE 7860
CMD ["sh", "deploy/start_cloud.sh"]
