#!/bin/sh
set -eu

rm -f /app/controller/stop
nohup /app/controller/run.sh >/app/controller/controller.log 2>&1 &
printf '%s\n' "$!" > /app/controller/supervisor.pid

attempt=0
while [ "$attempt" -lt 900 ]; do
  status=$(curl -fsS http://control-plane:8000/status || true)
  printf '%s\n' "$status"
  if printf '%s' "$status" | jq -e '.complete == true' >/dev/null 2>&1; then
    exit 0
  fi
  attempt=$((attempt + 1))
  sleep 1
done

echo "evaluation did not complete" >&2
exit 1

