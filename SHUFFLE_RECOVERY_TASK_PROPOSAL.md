# Proposal: speculative shuffle recovery

## Problem

A compact Python service models the commit coordinator used by a distributed
research-data ingestion pipeline. Worker attempts write immutable fragment
files. The coordinator consumes an append-only event stream, elects the attempt
authorized by each commit token, publishes output manifests, and checkpoints
source progress so a later invocation can resume.

The supplied implementation works for one attempt per partition. Under
speculative execution, adaptive partition coalescing, and a driver crash, it can
publish a losing attempt, skip an unprocessed source range, or count a committed
range twice. The agent repairs the existing package under `/app/coordinator`.

The evaluator runs the submitted coordinator against fresh traces and fragment
stores after the agent exits. It terminates one invocation during a documented
commit window, then invokes the coordinator again with the same state and
output directories.

## Domain contract

Three identities coexist and must not be conflated:

- A source range is immutable: `(source_split_id, start_offset, end_offset)`.
- A logical task is scoped by stage attempt and source range. Output partition
  numbers are topology labels and may be reused after adaptive coalescing.
- A worker attempt is an execution of one logical task. Only the attempt named
  by the coordinator-issued commit token may contribute fragments.

Progress is source coverage, not an output-partition high-water mark. Adjacent
coverage intervals may be merged; gaps may not. A topology change can merge or
split output partitions without changing source coverage.

Fragments are immutable and content-addressed. Publishing consists of writing
a prepared manifest, durably recording its commit token and source coverage,
atomically promoting the manifest, and only then making the corresponding
coverage resumable. A crash may happen between any two of those boundaries.
Recovery must distinguish a committed manifest awaiting checkpoint repair from
an uncommitted prepared manifest belonging to a losing or revoked attempt.

Event delivery is at least once. Stage retries reuse partition labels but have
new stage-attempt IDs and invalidate commit authority from the failed stage.

## Existing package

The starter is intentionally realistic and split across modules:

- `identity.py`: task, attempt, and source-range identities;
- `intervals.py`: source coverage normalization and gap detection;
- `events.py`: event decoding and stage/topology reduction;
- `arbitration.py`: commit-token ownership and speculative attempt fencing;
- `manifest.py`: prepared/committed manifest format and atomic publication;
- `checkpoint.py`: durable coordinator snapshot and recovery;
- `engine.py`: ordering between event reduction, publication, and progress;
- `cli.py`: invocation and resume behavior.

The modules contain several plausible implementation defects. No single fix is
sufficient. In particular, the public incident can improve after commit-token
arbitration is fixed while remaining corrupt after an adaptive repartition and
crash.

## Agent-visible diagnostics

`/app/reproduce.sh` resets and runs a public incident. It reports semantic
invariants and shows the first divergent source range, but does not expose the
hidden traces or expected manifests. Small focused fixtures allow module-level
experiments.

The public incident exercises speculative attempts and duplicate events. The
spec explicitly documents stage retries, adaptive topology changes, interval
coverage, publication ordering, and abrupt termination even where the public
trace does not combine them.

## Verification

The separate verifier creates hidden event traces and worker fragments, then
executes only the collected `/app/coordinator` artifact as an unprivileged
user. A root-owned supervisor stops the first process during a prepared or
promoted commit window and launches a second process against preserved state.

A compact trusted reference reducer derives expected results directly from the
hidden source records, commit-token ledger, and stage lifecycle. Tests check:

1. exact output record membership and transformed values;
2. exactly one authorized attempt per immutable logical task;
3. no fragment from a revoked stage or losing speculative attempt;
4. source coverage is complete, disjoint, and gap-free;
5. adaptive partition changes do not alter source progress;
6. committed manifests and checkpoints agree after crash recovery;
7. duplicate event replay is idempotent;
8. a second identical resume makes no filesystem or manifest changes;
9. append-only audit integrity and completion within the availability budget.

Reward is binary. Candidate code cannot read the verifier source, trusted
reference state, or reward channel.

## Reference solution

The oracle introduces canonical immutable identities, represents progress as
normalized source intervals, scopes commit authority by stage attempt and
logical source range, and implements a small manifest state machine. Recovery
first validates promoted manifests and repairs checkpoint coverage, then
discards prepared manifests lacking current commit authority. Checkpoints use
atomic replace plus file and directory fsync.

An expert who knows the invariants can implement the repair in a few hours. The
difficulty is discovering that apparently independent attempt arbitration,
adaptive planning, and crash recovery all depend on the same identity and
ordering model.

## Why this is a stronger task shape

This is not another greenfield implementation of a familiar abstraction. A
frontier agent must understand an existing multi-file system, use behavioral
traces, find more than one real defect, and resist stopping after a partial fix
improves the public incident. The task is grounded in production Spark-style
speculation, adaptive execution, and checkpoint recovery, while the codebase
and exact interaction are original.

## Probe result

The implemented task passed all static checks. Oracle scored 1.0 in four total
runs, including a 3/3 repeatability job; nop scored 0.0. Codex GPT-5.5 xhigh
then solved all 16 verifier checks legitimately in 30m51s
(`jobs/2026-08-21__22-50-05`).

Trajectory review showed that the normative specification exposed a clean
decomposition into source-range identity, latest-grant arbitration, committed
manifest recovery, canonical coverage, and durable publication. Codex inferred
the hidden interaction families and authored matching local simulations before
submitting. This checksum is therefore a useful hard debugging task but does
not meet the assignment's model-failure gate; adding more traces on the same
contract would be test accumulation rather than a new difficulty source.
