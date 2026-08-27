#!/bin/sh
set -eu
curl -fsS "$CUSTOMER_STATUS_URL" | jq .
