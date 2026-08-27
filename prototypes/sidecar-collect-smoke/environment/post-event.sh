#!/bin/sh
set -eu

attempt=0
while [ "$attempt" -lt 30 ]; do
  if curl -fsS -X POST http://auditor:8000/event >/dev/null; then
    exit 0
  fi
  attempt=$((attempt + 1))
  sleep 1
done

exit 1

