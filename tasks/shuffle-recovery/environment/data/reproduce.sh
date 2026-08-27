#!/bin/sh
set -eu

work=/tmp/shuffle-public
rm -rf "$work"
python /app/public/make_case.py "$work"
set +e
/app/coordinator/run.sh "$work"
code=$?
set -e
python /app/public/check_case.py "$work"
exit "$code"
