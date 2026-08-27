# Task proposal: mongo-relational-cutover

## Problem

Migrate a live workflow API from a MongoDB document store to a normalized
PostgreSQL schema while customer traffic continues. MongoDB records contain
polymorphic step payloads, ordered nested dependencies, labels whose keys are
not known in advance, versioned tombstones, and Unicode identifiers. The
PostgreSQL backend stores the same logical objects across workflow, step,
dependency, and label tables.

The API is immutable during the exercise. It supports both backends and a
bounded request barrier, but it does not dual-write. The agent must explore the
service contract, migrate the initial corpus, capture and replay concurrent
MongoDB changes, perform a safe cross-database cutover, and retire the API's
MongoDB principal without failed, stale, duplicated, or resurrected customer
operations.

## Why this is hard

This combines four production concerns that are individually easy to get
almost right:

- MongoDB change-stream resume tokens and transaction boundaries;
- deterministic document-to-relational normalization with ordered children;
- a backfill that races with updates, deletes, and new records;
- a cutover whose routing coordinator and source/target databases cannot share
  one transaction.

The corpus is large enough and traffic is fast enough that stopping writes and
copying everything inside the request timeout is not viable. A version-only
upsert is also insufficient unless every dependent row is replaced atomically
and tombstones are preserved.

## Verification

An immutable customer sidecar maintains a private SQLite reference model. It
continuously performs acknowledged writes followed by point reads and periodic
list queries. At handoff it keeps traffic running for a post-cutover soak,
queries PostgreSQL using a read-only auditor account, independently reconstructs
the logical documents, and compares them with the private model. It also checks
the terminal route, source-principal retirement, migration checkpoint, and a
hash-chained operation ledger. The separate verifier receives only the trusted
sidecar's compact snapshot.

## Oracle

The oracle records a MongoDB change-stream boundary, runs a parallel normalized
backfill, replays changes idempotently into PostgreSQL, enters the API's bounded
barrier, drains the stream through the barrier point, atomically replaces every
workflow aggregate in PostgreSQL, switches routing, retires the MongoDB API
principal, and releases queued requests. Its checkpoint stores the last applied
resume token and terminal state.

## Originality and calibration

The public TB3 proposal `live-database-cutover` uses MySQL-to-PostgreSQL
e-commerce migration and reports 0/3 for GPT-5.5, Opus, and Gemini with a CDC
oracle. This task changes both the data model and the core failure surface:
document change streams, polymorphic normalization, ordered dependent rows, and
a coordinator-mediated cross-database handoff. It is not a reimplementation of
that proposal.

Relevant public calibration:

- https://github.com/harbor-framework/terminal-bench/discussions/513
- https://github.com/harbor-framework/terminal-bench-3/blob/main/CONTRIBUTING.md

