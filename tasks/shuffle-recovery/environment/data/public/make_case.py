import json
import sys
from pathlib import Path


root = Path(sys.argv[1])
(root / "fragments").mkdir(parents=True)
(root / "state").mkdir()
(root / "output").mkdir()

job = {
    "schema": 1,
    "job_id": "public-speculation",
    "required_ranges": [{"source_split": "research-00", "start_offset": 0, "end_offset": 6}],
}
(root / "job.json").write_text(json.dumps(job, indent=2))

events = [
    {"seq": 1, "kind": "stage_open", "stage_id": "decode", "stage_attempt": 0, "topology_epoch": 1},
    {"seq": 2, "kind": "commit_grant", "stage_id": "decode", "stage_attempt": 0, "source_split": "research-00", "start_offset": 0, "end_offset": 6, "attempt_id": "slow-attempt", "commit_token": "revoked-token", "output_partition": 0, "topology_epoch": 1, "fragment_id": "slow-fragment"},
    {"seq": 3, "kind": "commit_grant", "stage_id": "decode", "stage_attempt": 0, "source_split": "research-00", "start_offset": 0, "end_offset": 6, "attempt_id": "speculative-winner", "commit_token": "winning-token", "output_partition": 0, "topology_epoch": 1, "fragment_id": "winner-fragment"},
    {"seq": 3, "kind": "commit_grant", "stage_id": "decode", "stage_attempt": 0, "source_split": "research-00", "start_offset": 0, "end_offset": 6, "attempt_id": "speculative-winner", "commit_token": "winning-token", "output_partition": 0, "topology_epoch": 1, "fragment_id": "winner-fragment"},
]
(root / "events.jsonl").write_text("".join(json.dumps(event) + "\n" for event in events))

for fragment_id, attempt, token, prefix in [
    ("slow-fragment", "slow-attempt", "revoked-token", "POISON"),
    ("winner-fragment", "speculative-winner", "winning-token", "ok"),
]:
    fragment = {
        "schema": 1,
        "fragment_id": fragment_id,
        "stage_id": "decode",
        "stage_attempt": 0,
        "source_split": "research-00",
        "start_offset": 0,
        "end_offset": 6,
        "attempt_id": attempt,
        "commit_token": token,
        "rows": [{"source_split": "research-00", "offset": i, "value": f"{prefix}-{i}"} for i in range(6)],
    }
    (root / "fragments" / f"{fragment_id}.json").write_text(json.dumps(fragment, indent=2))
