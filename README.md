# mongo-relational-cutover — Terminal-Bench 3 task

This repository contains one original Terminal-Bench 3 task prepared for the
Klavis AI Founding Engineer coding assignment.

## Task

`mongo-relational-cutover` asks an agent to perform an online zero-downtime
migration of a live workflow service from MongoDB to a normalized PostgreSQL
schema. The API keeps serving concurrent customer traffic throughout. The
evaluator owns the customer workload and its private reference model; it
continues traffic across the cutover moment and reconstructs every acknowledged
workflow from PostgreSQL after the agent finishes.

The migration must:

- consume a MongoDB change stream that overlaps a large bulk-copy phase;
- normalize polymorphic workflow documents into four dependent PostgreSQL
  tables without violating foreign-key or contiguity invariants;
- coordinate a brief admission barrier through Redis so no request is lost;
- durably commit a terminal `migration.status` row (with resume token, event
  counter, and source-drain marker);
- retire the MongoDB source path — user, collection, and database — so no
  fallback remains.

Reward is binary. Correctness has to hold under live traffic and a private
digest comparison against the customer's reference model.

## Layout

```text
tasks/mongo-relational-cutover/  active submission task
iterations/                      preserved earlier task designs (solved variants)
prototypes/                      Harbor sidecar-collection smoke test
checks/                          current local TB3 static checks
rubrics-reference/               implementation and trial-analysis rubrics
RUNBOOK.md                       exact commands to reproduce every trial
RESULTS.md                       job directories + verifier outcomes per trial
FAILURE_ANALYSIS.md              per-model failure walkthrough
```

## Current validation

- Static checks: all 22 pass.
- Oracle: reward 1.0, zero exceptions.
- Nop: reward 0.0, zero exceptions.
- Codex GPT-5.5 xhigh, three standard trials: `[1.0, 0.0, 1.0]` — mean 0.333, one genuine model failure.
- Claude Opus 5 max, three standard trials: `[1.0, 1.0, 1.0]` — mean 1.000, no failures.

The task defeats Codex GPT-5.5 xhigh once in three attempts (real "faulty
inference under concurrent writes" failure) but Opus 5 max solved all three.
The submission therefore **does not** satisfy the Klavis assignment's
"all three trials must fail for both agents" bar; it is presented as an
adversarial variance study. See `RUNBOOK.md` for exact commands and
`FAILURE_ANALYSIS.md` for the per-trial walkthrough, the failed hardening
attempt, and the direction I would try next.

Personal Pro-tier subscription caveat: several trials had to be rerun after
`ApiUsageLimitError` / `ApiRateLimitError` / `AgentTimeoutError` — all on the
assignment's exclusion list — so the reported table only contains clean
numeric measurements.

## License

MIT — see `LICENSE`.
