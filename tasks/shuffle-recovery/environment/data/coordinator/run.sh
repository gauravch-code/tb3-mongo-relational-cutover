#!/bin/sh
set -eu
cd /app
exec python -m coordinator.cli "$@"
