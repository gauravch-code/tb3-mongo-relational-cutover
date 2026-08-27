#!/bin/sh
set -u

chmod 700 /logs/verifier
if python /tests/verify.py; then
  printf '1' > /logs/verifier/reward.txt
else
  printf '0' > /logs/verifier/reward.txt
  exit 1
fi

