FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OUTPUT_DIR=/app/output IMAGEIO_FFMPEG_EXE=/usr/bin/ffmpeg AUTO_UPLOAD=false FACEBOOK_AUTO_UPLOAD=false ALLOW_INTERACTIVE_OAUTH=false
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core espeak-ng libespeak1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN useradd --create-home --uid 10001 agent && mkdir -p /app/output && chown -R agent:agent /app
COPY --chown=agent:agent *.py ./
USER agent
ENTRYPOINT ["python", "agent.py"]
