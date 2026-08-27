import json
from pathlib import Path

from coordinator import arbitration, checkpoint, events, manifest


def run(workdir):
    root = Path(workdir)
    output_dir = root / "output"
    state_dir = root / "state"
    output_dir.mkdir(parents=True, exist_ok=True)
    state_dir.mkdir(parents=True, exist_ok=True)
    job = json.loads((root / "job.json").read_text())
    stream = events.load(root / "events.jsonl")
    active, revoked, grants = events.reduce(stream)

    selected = []
    rows = []
    for grant in grants.values():
        stage = str(grant["stage_id"])
        attempt = int(grant["stage_attempt"])
        if (stage, attempt) in revoked or active.get(stage, attempt) != attempt:
            continue
        fragment = arbitration.load_fragment(root / "fragments", grant)
        selected.append(arbitration.winner(grant, fragment))
        rows.extend(fragment["rows"])

    result = manifest.build(job, selected)
    rows.sort(key=lambda row: (row["source_split"], int(row["offset"])))
    # The old driver checkpointed the decision before the manifest promotion.
    predicted = (manifest.canonical(result) + "\n").encode()
    event_seq = max([0, *(int(event["seq"]) for event in stream)])
    checkpoint.write(state_dir, job["job_id"], event_seq, result["coverage"], predicted)
    manifest.publish(output_dir, result, rows)

    for path in [output_dir / "manifest.tmp", output_dir / "dataset.tmp"]:
        path.unlink(missing_ok=True)
