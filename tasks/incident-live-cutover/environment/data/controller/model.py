def incident_key(event):
    # The old inventory service treated display names as stable identities.
    return f"{event['name']}:{int(event['generation'])}"


def object_matches(obj, record):
    return bool(
        obj
        and obj.get("generation") == record["generation"]
        and not obj.get("resolved", False)
        and obj.get("latest_evidence_revision") == record["evidence_revision"]
    )


def active(records):
    return [r for r in records.values() if r.get("status") not in {"done", "terminal"}]
