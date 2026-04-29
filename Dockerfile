FROM python:3.12-slim

WORKDIR /app
COPY freeze_bot.py /app/freeze_bot.py

RUN mkdir -p /app/state

ENV STATE_FILE=/app/state/seen.json
ENV POLL_INTERVAL=300
ENV SIGNATURE_LIMIT=50

CMD ["python3", "/app/freeze_bot.py"]
