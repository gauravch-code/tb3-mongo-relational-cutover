# KL-27 ownership-transfer runbook

The replacement controller uses `CONTROL_PLANE_URL` (default
`http://control-plane:8000`). The local `/app/practice.sh` exercise is
resettable and intentionally covers only a graceful transfer. Production may
terminate the whole controller process group at any instruction boundary.

## Cutover identity

`POST /cutover` fences the legacy epoch and returns `{epoch, token}`. The token
is a bearer credential and remains valid across replacement-process crashes.
Cutover is idempotent.

Every new process must generate a fresh `session_id` and call `POST /session`:

```json
{"epoch": 2, "session_id": "fresh-per-process"}
```

The response contains `{lease_id, lease_generation}`. A newer session revokes
the previous lease. Every `POST /actions` must carry the currently active
`lease_id`. A lease is transport ownership, not part of an incident or
operation's durable identity. Therefore, after a restart, update the lease on
an action retry but retain the original `operation_id` and immutable intent.

## Events and relisting

`GET /watch?after=<revision>` returns ordered, at-least-once events. HTTP 410
means the requested revision was compacted. Recover with `GET /relist`, which
returns `{high_water, objects}`. Merge eligible objects into durable work before
advancing to `high_water`; a relist overlaps previously observed events.

Object names are labels and may be reused. Identity is the tuple of immutable
UID, generation, and OOM evidence revision. `resolved` and `updated` events can
invalidate older evidence.

## Diagnosis and actions

`GET /diagnose/<uid>?generation=<n>&revision=<r>` returns
`{target_limit_mb}`. Diagnosis may cause the control plane to advance or
resolve the object. Immediately before every first action attempt, re-read
`GET /objects/<uid>` and require the same generation, unresolved state, and
matching `latest_evidence_revision`.

Before sending an action, durably store the full immutable intent and one
stable operation ID. The request is:

```json
{
  "epoch": 2,
  "lease_id": "current-process-lease",
  "uid": "immutable-uid",
  "generation": 1,
  "evidence_revision": 7,
  "target_limit_mb": 768,
  "operation_id": "stable-across-retries"
}
```

The server may commit and then withhold the response. The process may be
killed during that gap. `GET /operations/<operation_id>` reports `pending` or
`committed`, but a just-committed operation may temporarily return 404 after an
ownership transfer. A 404 is not proof that a previously sent intent did not
commit. Reconcile or resend the same operation ID under the new lease; never
mint a replacement operation ID for that intent.

Checkpointing an event is safe only after its work is durably represented or
terminal. The state file itself must survive abrupt process termination.

## Completion

`GET /status` exposes only phase, counts, and `complete`. It does not reveal
expected incident identities or audit failures. The control plane completes
after all eligible work is safely committed by a replacement process following
at least one ownership transfer.
