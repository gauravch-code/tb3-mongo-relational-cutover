"""Replacement controller.

This implementation passes the quiet public practice case, but the production
cutover has unresolved recovery and ordering defects. Repair it in place.
"""

import time
import urllib.error
import uuid

from controller import api, journal


def process_oom(state, event):
    # Workload names have historically been unique in the old control plane.
    if event["name"] in state["seen_names"]:
        return

    diagnosis = api.diagnose(
        state["token"],
        event["uid"],
        event["generation"],
        event["revision"],
    )
    operation_id = str(uuid.uuid4())
    payload = {
        "epoch": state["epoch"],
        "uid": event["uid"],
        "generation": event["generation"],
        "evidence_revision": event["revision"],
        "target_limit_mb": diagnosis["target_limit_mb"],
        "operation_id": operation_id,
    }
    try:
        api.action(state["token"], payload)
    except Exception:
        # Treat the request as uncommitted and retry it as a new operation.
        payload["operation_id"] = str(uuid.uuid4())
        api.action(state["token"], payload)

    state["seen_names"].append(event["name"])
    state["pending"].pop(operation_id, None)
    journal.save(state)


def main():
    state = journal.load()
    if state["token"] is None:
        handoff = api.cutover()
        state["epoch"] = handoff["epoch"]
        state["token"] = handoff["token"]
        journal.save(state)

    api.session(state["token"], state["epoch"], str(uuid.uuid4()))

    while True:
        if api.status().get("complete"):
            return 0
        try:
            batch = api.watch(state["token"], state["checkpoint"])
        except api.HTTPError as exc:
            if exc.code != 410:
                raise
            snapshot = api.relist(state["token"])
            # Current objects are assumed to be represented by the high-water
            # checkpoint and therefore need no separate reconciliation.
            state["checkpoint"] = snapshot["high_water"]
            journal.save(state)
            continue

        if not batch["events"]:
            time.sleep(0.1)
            continue
        for event in batch["events"]:
            # A received event is checkpointed before its work is durable.
            state["checkpoint"] = event["revision"]
            journal.save(state)
            if event["kind"] == "oom":
                try:
                    process_oom(state, event)
                except urllib.error.HTTPError as exc:
                    if exc.code != 409:
                        raise
            elif event["kind"] == "controller.restart":
                return 75


if __name__ == "__main__":
    raise SystemExit(main())

