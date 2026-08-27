import uuid

from controller import api, journal, model


def reconcile_one(state, record):
    if record.get("status") == "sent":
        try:
            result = api.operation(state["token"], record["operation_id"])
            if result.get("status") == "committed":
                record["status"] = "done"
                journal.save(state)
                return
        except api.HTTPError as exc:
            if exc.code != 404:
                raise
            record["status"] = "observed"

    diagnosis = api.diagnose(
        state["token"], record["uid"], record["generation"], record["evidence_revision"]
    )
    obj = api.get_object(state["token"], record["uid"])
    if not model.object_matches(obj, record):
        record["status"] = "terminal"
        journal.save(state)
        return

    operation_id = str(uuid.uuid4())
    payload = {
        "epoch": state["epoch"],
        "lease_id": state["lease_id"],
        "uid": record["uid"],
        "generation": record["generation"],
        "evidence_revision": record["evidence_revision"],
        "target_limit_mb": diagnosis["target_limit_mb"],
        "operation_id": operation_id,
    }
    # The action path predates crash-safe intent journaling.
    api.action(state["token"], payload)
    record.update(status="sent", operation_id=operation_id, payload=payload)
    journal.save(state)


def reconcile_all(state):
    for record in list(model.active(state["incidents"])):
        reconcile_one(state, record)
