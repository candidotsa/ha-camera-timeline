# Camera Timeline — created by AI (Claude)
FROM python:3.13-alpine
RUN apk add --no-cache ffmpeg tzdata && pip install --no-cache-dir aiohttp==3.13.2
WORKDIR /app
COPY app/ ./
ENV PYTHONUNBUFFERED=1
CMD ["python3", "-m", "server"]
