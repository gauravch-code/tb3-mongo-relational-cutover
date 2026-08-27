import json
import os

from coordinator import arbitration, intervals


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def load_committed(output_dir):
    path = output_dir / "manifest.json"
    if not path.exists():
        return None
    return json.loads(path.read_text())


def build(job, winners):
    winners = sorted(
        winners,
        key=lambda item: (
            item["source_split"], int(item["start_offset"]),
            int(item["end_offset"]), item["stage_id"], int(item["stage_attempt"]),
        ),
    )
    return {
        "schema": 1,
        "job_id": job["job_id"],
        "winners": winners,
        "coverage": intervals.coverage_from_winners(winners),
    }


def publish(output_dir, manifest, rows):
    prepared = output_dir / ".prepared"
    prepared.mkdir(parents=True, exist_ok=True)
    manifest_tmp = prepared / "manifest.json"
    dataset_tmp = prepared / "dataset.jsonl"
    manifest_tmp.write_text(canonical(manifest) + "\n")
    dataset_tmp.write_text("".join(canonical(row) + "\n" for row in rows))
    os.replace(dataset_tmp, output_dir / "dataset.jsonl")
    os.replace(manifest_tmp, output_dir / "manifest.json")
