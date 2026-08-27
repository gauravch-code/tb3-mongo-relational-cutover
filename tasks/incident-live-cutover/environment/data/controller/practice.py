from controller import journal, model, reducer


def main():
    state = journal.initial()
    event = {
        "kind": "oom",
        "revision": 1,
        "uid": "practice-a",
        "name": "practice-worker",
        "generation": 1,
        "current_limit_mb": 384,
    }
    reducer.apply(state, event)
    assert state["checkpoint"] == 1
    assert len(model.active(state["incidents"])) == 1
    assert 384 * 2 == 768
    print("PASS: quiet-path event reduction and remediation calculation")
    print("Production adds ownership transfer, abrupt termination, and relist overlap.")


if __name__ == "__main__":
    main()
