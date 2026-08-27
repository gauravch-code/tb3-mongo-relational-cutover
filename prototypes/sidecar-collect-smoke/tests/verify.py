import json
from pathlib import Path


snapshot = Path("/tmp/audit-snapshot.json")
assert snapshot.is_file(), "sidecar snapshot was not collected"
payload = json.loads(snapshot.read_text())
assert payload == {"events": 1}, payload
print("trusted sidecar snapshot collected after main stopped")

