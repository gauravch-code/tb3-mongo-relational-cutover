import hashlib
import json


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def fragment_digest(fragment):
    return hashlib.sha256(canonical_bytes(fragment)).hexdigest()


def load_fragment(fragment_dir, grant):
    path = fragment_dir / f"{grant['fragment_id']}.json"
    fragment = json.loads(path.read_text())
    fields = (
        "fragment_id", "stage_id", "stage_attempt", "source_split",
        "start_offset", "end_offset", "attempt_id", "commit_token",
    )
    if any(fragment.get(field) != grant.get(field) for field in fields):
        raise ValueError(f"fragment identity mismatch: {path.name}")
    offsets = [int(row["offset"]) for row in fragment.get("rows", [])]
    expected = list(range(int(grant["start_offset"]), int(grant["end_offset"])))
    if sorted(offsets) != expected:
        raise ValueError(f"fragment coverage mismatch: {path.name}")
    return fragment


def winner(grant, fragment):
    result = {key: grant[key] for key in (
        "stage_id", "stage_attempt", "source_split", "start_offset",
        "end_offset", "attempt_id", "commit_token", "output_partition",
        "topology_epoch", "fragment_id",
    )}
    result["fragment_sha256"] = fragment_digest(fragment)
    return result
