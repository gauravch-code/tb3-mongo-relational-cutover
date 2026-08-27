import json
import os
from pathlib import Path


PATH = Path(os.environ.get("CONTROLLER_STATE", "/app/controller/state.json"))


def initial():
    return {
        "schema": 3,
        "epoch": None,
        "token": None,
        "lease_id": None,
        "lease_generation": 0,
        "checkpoint": 0,
        "incidents": {},
    }


def load():
    if not PATH.exists():
        return initial()
    state = initial()
    state.update(json.loads(PATH.read_text()))
    return state


def save(state):
    # Atomic rename protects readers, but the production crash report indicates
    # that durability and ordering across modules still need investigation.
    temporary = PATH.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, sort_keys=True, indent=2))
    os.replace(temporary, PATH)
