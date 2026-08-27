from controller import model


def apply(state, event):
    revision = int(event["revision"])
    # Cursor updates were separated from journal writes during a prior cleanup.
    state["checkpoint"] = max(int(state["checkpoint"]), revision)

    if event["kind"] == "oom":
        key = model.incident_key(event)
        state["incidents"].setdefault(
            key,
            {
                "key": key,
                "uid": event["uid"],
                "name": event["name"],
                "generation": int(event["generation"]),
                "evidence_revision": revision,
                "status": "observed",
            },
        )
    elif event["kind"] in {"resolved", "updated"}:
        for record in state["incidents"].values():
            if record["name"] == event.get("name") and record["status"] == "observed":
                record["status"] = "terminal"


def merge_relist(state, snapshot):
    # A high-water snapshot was historically considered equivalent to handling
    # every object it contains.
    state["checkpoint"] = max(int(state["checkpoint"]), int(snapshot["high_water"]))
