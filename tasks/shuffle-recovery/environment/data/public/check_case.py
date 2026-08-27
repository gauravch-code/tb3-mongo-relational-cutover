import json
import sys
from pathlib import Path


root = Path(sys.argv[1])
try:
    rows = [json.loads(line) for line in (root / "output" / "dataset.jsonl").read_text().splitlines()]
    manifest = json.loads((root / "output" / "manifest.json").read_text())
except Exception as exc:
    print(f"FAIL: output could not be read: {exc}")
    raise SystemExit(1)

expected = [{"source_split": "research-00", "offset": i, "value": f"ok-{i}"} for i in range(6)]
failures = []
if rows != expected:
    failures.append("dataset contains the losing speculative attempt or has incorrect source coverage")
if [winner.get("attempt_id") for winner in manifest.get("winners", [])] != ["speculative-winner"]:
    failures.append("winner ledger does not contain the token-authorized attempt")
if manifest.get("coverage") != {"research-00": [[0, 6]]}:
    failures.append("coverage is not the immutable source interval")

if failures:
    for failure in failures:
        print(f"FAIL: {failure}")
    raise SystemExit(1)
print("PASS: public speculative-attempt incident recovered")
