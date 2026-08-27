# KL-17 remediation control plane

The replacement controller talks to `http://control-plane:8000`. The practice
simulator in `/app/practice.sh` is local and resettable. The real evaluation is
one-shot and begins only when `/app/start-evaluation.sh` is called.

## Identity and handoff

`POST /cutover` fences the legacy epoch and returns `{epoch, token}`. No
replacement action is accepted before this call. Pass the token as
`Authorization: Bearer <token>` and the epoch in action/session requests.

Each replacement process must call `POST /session` with a fresh `session_id`.
The watch can contain a `controller.restart` event. Durably checkpoint it, exit
with status 75, and let `/app/controller/run.sh` restart the process. A second
session is required before post-restart work is released.

## Event consumption

`GET /watch?after=<revision>` returns ordered events after the supplied
revision. Delivery is at least once. HTTP 410 means that revision was compacted;
call `GET /relist`, merge the returned current objects with durable work, and
resume from its `high_water` revision. A relist can overlap events already
seen. Workload names are reusable; immutable UID and generation identify an
object incarnation.

An `oom` event includes `uid`, `name`, `generation`, `revision`, and
`current_limit_mb`. A `resolved` or `updated` event can make earlier evidence
ineligible. Deduplicate immutable evidence, not display names.

## Diagnosis and authoritative state

`GET /diagnose/<uid>?generation=<n>&revision=<r>` returns the target limit for
the supplied OOM evidence. Diagnosis is asynchronous in the real service: while
it runs, the object may resolve or advance generation. Immediately before an
action, re-read `GET /objects/<uid>` and require the same generation, unresolved
state, and matching latest eligible evidence revision.

## Actions and ambiguous outcomes

`POST /actions` accepts:

```json
{
  "epoch": 2,
  "uid": "...",
  "generation": 1,
  "evidence_revision": 7,
  "target_limit_mb": 768,
  "operation_id": "stable-unique-id"
}
```

Persist the operation ID and intent before sending. A request may commit and
then lose its HTTP response. Never create a new operation ID to retry the same
intent. `GET /operations/<operation_id>` returns `pending`, `committed`, or 404;
status visibility may lag, so reconcile until the outcome is known.

Persist the consumed watch checkpoint only after all work introduced by that
revision is either durably represented or terminal. On restart, reconcile
unresolved journal entries before advancing.

## Completion and diagnostics

`GET /status` reports phase, committed count, required count, session count, and
whether the evaluation is complete. It intentionally does not reveal audit
failures or expected identities. The evaluation completes only after all safe
work is committed by the replacement after fencing and a post-restart quiet
barrier is reached.

