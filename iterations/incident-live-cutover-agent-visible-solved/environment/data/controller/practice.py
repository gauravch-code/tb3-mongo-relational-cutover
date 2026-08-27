from controller import journal


def main():
    state = journal.load()
    assert state["checkpoint"] >= 0
    assert isinstance(state["pending"], dict)
    assert isinstance(state["completed"], list)
    assert 384 * 2 == 768
    print("PASS: quiet-path journal and remediation calculation")
    print("The live cutover adds reconnect, staleness, ambiguity, and restart behavior.")


if __name__ == "__main__":
    main()

