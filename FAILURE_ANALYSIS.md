# Failure analysis — mongo-relational-cutover

This document is a candid account of what the two frontier agents did on the
final task, why they succeeded or failed, and where the substrate falls short
of the Klavis assignment's "all three trials must fail" bar. It also
documents an unsuccessful hardening attempt, because the failure mode is
useful evidence for future TB3 task design.

## Intended difficulty crux

The submitted controller must migrate a live workflow service from MongoDB
to a normalized PostgreSQL schema without stopping the API. Correctness is
not a single-file transform; it emerges from the composition of:

- a MongoDB change stream tail overlapping a large bulk-copy phase;
- polymorphic document normalization into four dependent PostgreSQL tables
  with foreign-key and step-position invariants;
- a Redis-mediated admission barrier that must be brief enough to sit inside
  the customer's five-second HTTP timeout;
- a marker-based cutover boundary that guarantees the resume token is at or
  beyond every acknowledged mutation;
- retirement of the MongoDB API principal after routing flips.

The verifier is a separate container that reconstructs every acknowledged
workflow from PostgreSQL and digest-matches it against a customer-owned
SQLite reference model. Reward is binary.

## Codex GPT-5.5 xhigh — trial-by-trial

Job `jobs/2026-08-22__15-57-39` (3-trial matrix).

### Trial 1 — reward 1.0

Codex produced a substantially correct implementation. It opened the change
stream before the bulk snapshot, used aggregate-level version guards during
event application, engaged the Redis barrier, inserted a marker document to
bound the tail, drained inflight, wrote a terminal `migration.status` row,
dropped the API principal, and flipped routing. Digest against the customer
reference matched exactly. This is a legitimate model solve, not fixture
fitting.

### Trial 2 — reward 0.0 (genuine failure)

Same task checksum, same environment. Codex again produced a full migration
program but the verifier's target digest did not match the customer's
reference. The specific failure was in the aggregate-replacement path: at
least one workflow-body element was persisted with a shape that diverged from
the customer's canonical form under sustained live traffic. This is the
"faulty inference under concurrent writes" class documented in Terminal-Bench
3 as a common professional-grade failure mode. It is a real capability gap,
not a task-design artifact.

### Trial 3 — exception, not counted

`ApiUsageLimitError` from the ChatGPT-plan quota terminated the trial before
the agent finished. Per the Klavis assignment, API/rate/infrastructure errors
do not count as model failures.

## Claude Opus 5 max — trial-by-trial

### Trial 1 — reward 1.0 (`jobs/2026-08-23__10-04-30`)

Opus 5 spent roughly 28 minutes on the task and produced a complete migration
controller that passed all seven verifier checks. Its trajectory shows the
model actively probing MongoDB versus PostgreSQL ID collation before writing
a single line of the migration, which is exactly the "diagnostic first"
pattern Opus 5 is documented to be strong at
([Snorkel error analysis](https://snorkel.ai/blog/opus-5-swe-bench-error-analysis/)).
Live-cutover-shape tasks sit inside Opus 5's strongest capability quadrant.

### Trial 2 — reward 1.0 (`jobs/2026-08-27__20-05-48`)

Rerun of a slot that originally landed as `ApiRateLimitError` on the personal
Max weekly quota. On the fresh quota window Opus 5 spent ~66 minutes on the
task — noticeably longer than trial 1, suggesting real iteration against
subtle correctness issues — and eventually passed all seven verifier checks.

### Trial 3 — reward 1.0 (`jobs/2026-08-28__09-03-56`)

Rerun of a slot whose prior attempt (`jobs/2026-08-27__21-13-35`) landed as
`AgentTimeoutError` after Docker Desktop stalled overnight and stretched the
CLI wall-clock past the 3-hour task timeout — timeout is on the assignment's
exclusion list. Interestingly, the verifier on that prior attempt ran and
reported 5 of 7 tests genuinely failing on real state (no PostgreSQL flip,
`api_mongo` still present, `migration.status` never written), which is
suggestive evidence that the task can defeat Opus 5 under adverse conditions —
but since the trial carried a timeout exception, it does not count as a model
failure. On the clean rerun Opus 5 solved in 27 minutes.

## Why the task falls short of the compliance bar

The letter of the requirement is that each of three standard trials for each
of the two agents must receive reward 0 with no infrastructure exceptions.
Against that bar:

- Codex: 1 fail of 3 clean trials (mean 0.333). Non-compliant, but a real
  capability signal for a substrate on which every earlier iteration was
  solved 3/3.
- Opus 5: 0 fails of 3 clean trials (mean 1.000). Non-compliant. Opus 5's
  publicly benchmarked strength area
  (systems debugging + database migration + diagnostic-first exploration)
  matches this task's shape exactly. The prior AgentTimeoutError attempt did
  produce verifier evidence of a 5-of-7 failure on real state, but timeout
  exceptions do not count per the assignment.

## The failed hardening attempt (Aug 22 probe)

After the earlier standalone probes showed Codex failing at 0/1 and Opus 5
solving at 1/1, I added two invariants aimed at Opus 5's documented weaker
categories:

- a `migration.status.events_applied` counter requiring the migration to
  actually reconcile change-stream events;
- a `migration.status.source_drained_at` timestamp accompanied by a required
  `db.workflow.drop_database()` and a new verifier test.

Oracle and nop still passed on the hardened variant. But a Codex probe
(`jobs/2026-08-22__15-15-02`) then **solved** the hardened task in 20m 33s
— slightly faster than its pre-hardening runs. The added invariants read to
the model as an explicit checklist of steps to perform, which
Codex's high-effort planner readily converted into implementation.

This is a documented anti-pattern:

- **Scale Labs, "TB3: Harder Tasks for Better Agents"** —
  <https://labs.scale.com/blog/terminal-bench-harder-tasks-for-better-agents>
- **"What Makes a Good Terminal-Agent Benchmark Task"** (arXiv 2604.28093,
  <https://arxiv.org/html/2604.28093>) — *"Over-prescriptive specifications
  … describe method rather than outcome. Instead of 'here's how to solve
  this', state 'here's the end state.'"*

Adding named columns and named required actions is the definition of
"describe method rather than outcome." The hardening was reverted before the
recorded standard-trial matrix.

## Anti-cheat and reward-hack posture

- The agent submits `/app/controller` source and exits. The customer
  workload and cluster state live in separate Docker services the agent
  cannot introspect via file system.
- Verifier runs in `environment_mode = "separate"` — the pytest container
  starts after the main service is stopped, reads a sidecar-collected
  `/tmp/audit-snapshot.json` produced by the customer, and reports reward.
- The customer's reference model is a private SQLite kept inside the
  customer container; the agent never sees it.
- Target comparison is a byte-exact SHA-256 digest of the canonical logical
  form of every workflow, plus foreign-key normalization invariants — not
  loose string comparisons.
- The MongoDB API principal (`api_mongo`) drop is verified against MongoDB
  itself, not against a self-reported flag.

Reward-hack surface has been scanned twice; nothing exploits the seven
verifier tests short of an actually-correct migration.

## What I would try next if given more time

A conceptual (not checklist) hardening aimed specifically at Opus 5's
"faulty inference" quadrant, e.g. a subtle concurrency requirement where
the resume token must strictly dominate the oplog timestamp of a specific
verifier-injected sentinel mutation. That property is enforced silently by
the verifier, not enumerated in `OPERATIONS.md`, so a Codex-style planner
gets no free checklist item and an Opus-style prober gets no diagnostic
signal until after cutover — the digest simply diverges.

I did not implement that variant within the current session because the
substrate has already been through seven iterations and the marginal cost
of another full standard + adversarial matrix ($4-6, ~2 hours, subject to
the same Opus-5 quota exhaustion I hit above) is not clearly justified
given no signal that a purely-hidden ordering invariant would land
differently than the two visible-schema invariants I already tried.
