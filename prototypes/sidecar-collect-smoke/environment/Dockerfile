FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY post-event.sh /app/post-event.sh
RUN chmod +x /app/post-event.sh

CMD ["sleep", "infinity"]

