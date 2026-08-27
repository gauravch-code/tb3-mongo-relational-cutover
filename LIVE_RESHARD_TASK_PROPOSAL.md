# Proposal: live tenant reshard

## Goal

Migrate a running multi-tenant document API from routing map v1 (two PostgreSQL
shards) to routing map v2 (three PostgreSQL shards) without interrupting
traffic, losing acknowledged writes, resurrecting deletes, or returning stale
versions. At completion the API must serve exclusively from v2 and remain
correct after the evaluator revokes access to the v1 schemas.

This is an operational task performed against a live environment, not a request
to submit replacement source for later execution.

## Environment

- `main`: agent workspace with PostgreSQL client tools, the API source, an
  operator runbook, and migration utilities that require investigation;
- `database`: PostgreSQL 17 containing `old_0`, `old_1`, `new_0`, `new_1`, and
  `new_2` schemas plus a small routing-control schema;
- `api`: FastAPI service continuously serving requests and reading routing mode
  from PostgreSQL without requiring restart;
- `customer`: inaccessible workload/audit sidecar issuing concurrent creates,
  compare-and-swap updates, reads, lists, and deletes across many tenants.

Tenant ownership under each map uses a documented stable hash. Each document
has an immutable ID, monotonically increasing version, payload, and deletion
tombstone. Transactions can race while the backfill is scanning.

## Required outcome

During the full agent session and a post-cutover soak:

- no request may fail or time out;
- every successful write must be immediately visible to subsequent reads from
  that customer stream;
- versions may never move backward;
- deleted documents may never reappear;
- list and point-read results must agree;
- v2 must contain exactly the terminal logical dataset;
- routing must be v2-only before the agent finishes;
- after v1 access is revoked, traffic must continue without errors;
- a second migration/resume invocation must be harmless.

The customer sidecar records a hash-chained audit ledger and a logical model of
all acknowledged operations. It exposes only coarse health counters to the
agent. Full expected identities and failure details are collected into the
separate verifier after the agent container stops.

## Difficulty crux

A snapshot copy alone races with updates and deletes. Switching reads before a
change stream is caught up creates stale results. Naive application dual-write
can acknowledge one shard while failing the other and does not order a backfill
against concurrent compare-and-swap updates. Copying only live rows resurrects
deletes when an older snapshot arrives after a tombstone.

The intended expert strategy is a database-level change journal plus an
idempotent version-guarded apply path:

1. install change capture on both v1 shards before taking the backfill fence;
2. backfill rows and tombstones into their v2 owners with monotonic upserts;
3. repeatedly drain the ordered journal into v2;
4. enter a bounded dual-read verification phase while writes remain available;
5. atomically change routing to v2 only after journal lag is zero;
6. continue draining/verification through the soak and make resume idempotent.

The task does not require this exact process; the verifier grades only outcomes.
The oracle uses it because it has wide timing margins and is restartable.

## Verification

The immutable customer sidecar owns request generation and the reference
logical state. A verifier collection hook snapshots its ledger and a database
auditor snapshot after the agent phase. Separate pytest checks:

1. zero failed or timed-out requests;
2. zero read-after-write, stale-version, resurrection, or list-consistency
   violations;
3. all acknowledged operations form an intact audit hash chain;
4. the API routing mode is v2-only;
5. v1 credentials are revoked before the final soak completes;
6. all three v2 shards exactly match the customer's terminal model;
7. no tenant is stored on the wrong v2 shard;
8. versions and tombstones are preserved exactly;
9. migration state reports zero lag and a terminal, resumable checkpoint;
10. post-revocation traffic remains healthy for the configured soak window.

Reward is binary. The customer and auditor containers are inaccessible to the
agent except through documented coarse status endpoints.

## Why this task is likely frontier-hard

The challenge is a real concurrent state transition, not a hidden collection
of static edge cases. Agents must inspect a richer multi-container environment,
choose a migration architecture, operate it while traffic changes the source,
measure lag, and perform an irreversible cutover only when invariants hold. An
analogous cross-engine live database cutover publicly reported 0/3 for GPT-5.5,
Opus 4.7, and Gemini 3.1 Pro while a CDC oracle passed 3/3. This proposal changes
the technical problem to online tenant resharding, versioned CAS updates, and
tombstone preservation within PostgreSQL.
