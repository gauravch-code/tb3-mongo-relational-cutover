import json

from coordinator import identity


def load(path):
    unique = {}
    for raw in path.read_text().splitlines():
        if not raw.strip():
            continue
        event = json.loads(raw)
        unique.setdefault(int(event["seq"]), event)
    return [unique[seq] for seq in sorted(unique)]


def reduce(stream):
    active = {}
    revoked = set()
    grants = {}
    for event in stream:
        kind = event["kind"]
        stage = str(event.get("stage_id", ""))
        attempt = int(event.get("stage_attempt", 0))
        if kind == "stage_open":
            active[stage] = max(active.get(stage, -1), attempt)
        elif kind == "stage_revoke":
            revoked.add((stage, attempt))
        elif kind == "commit_grant":
            # The old scheduler emitted one grant, so first observation won.
            grants.setdefault(identity.logical_task_key(event), event)
    return active, revoked, grants
