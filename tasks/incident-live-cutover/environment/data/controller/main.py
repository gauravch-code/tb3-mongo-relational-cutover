import time
import urllib.error
import uuid

from controller import api, journal, reconciler, reducer


def establish_process(state):
    if state["token"] is None:
        handoff = api.cutover()
        state["epoch"] = handoff["epoch"]
        state["token"] = handoff["token"]
    lease = api.session(state["token"], state["epoch"], str(uuid.uuid4()))
    state["lease_id"] = lease["lease_id"]
    state["lease_generation"] = lease["lease_generation"]
    journal.save(state)


def main():
    state = journal.load()
    establish_process(state)

    while True:
        if api.status().get("complete"):
            return 0
        try:
            batch = api.watch(state["token"], state["checkpoint"])
        except api.HTTPError as exc:
            if exc.code != 410:
                raise
            reducer.merge_relist(state, api.relist(state["token"]))
            journal.save(state)
            continue
        except (OSError, urllib.error.URLError):
            time.sleep(0.1)
            continue

        for event in batch.get("events", []):
            reducer.apply(state, event)
            journal.save(state)
        reconciler.reconcile_all(state)
        if not batch.get("events"):
            time.sleep(0.05)


if __name__ == "__main__":
    raise SystemExit(main())
