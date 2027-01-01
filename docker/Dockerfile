# Camera Timeline without Home Assistant — created by AI (Claude)
# docker build -f docker/Dockerfile -t camera-timeline .     (from the top folder)
FROM python:3.13-alpine
RUN apk add --no-cache ffmpeg tzdata && pip install --no-cache-dir aiohttp==3.13.2 pyyaml==6.0.5
WORKDIR /app
COPY camera_timeline/app/ ./
ENV PYTHONUNBUFFERED=1 CT_ALONE=1 CT_GO2RTC=http://go2rtc:1984
EXPOSE 8099
VOLUME /data
HEALTHCHECK --interval=1m --start-period=20s CMD wget -q -O /dev/null http://127.0.0.1:8099/login || exit 1
CMD ["python3", "-m", "server"]
