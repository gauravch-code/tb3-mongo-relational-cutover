# Task proposal: incident-live-cutover

## One-sentence outcome

Repair and hot-upgrade a running incident-remediation controller while a
Kubernetes-like control plane continues delivering alerts, without losing an
incident, applying a remediation twice, acting on stale evidence, or breaching
the service-availability budget.

## Why this task shape

The prior candidates in this repository were static, inspectable problems. An
agent could read all supplied code and data, construct a complete local model,
and iterate until fixed tests passed. This candidate instead makes correctness
emerge from the interaction of a running controller, a versioned event stream,
ambiguous network outcomes, persisted recovery state, and optimistic
concurrency in a separate control-plane service.

The work resembles a real SRE controller migration. It is not made difficult by
an undocumented output format, a giant input, computational pressure, or an
arbitrary secret. The hard part is preserving safety and liveness across a live
cutover when observation, durability, and side effects occur at different
times.

## Proposed agent instruction

The production incident-remediation loop in `/app/controller` must be upgraded
without stopping incoming alerts. The legacy controller is currently serving
traffic, but it cannot safely handle the control plane's new watch protocol and
will be retired during the maintenance window.

Use the operational notes, source, logs, and local control-plane APIs available
in `/app` to diagnose the system, repair the replacement controller, start it,
and complete the cutover. Throughout the evaluated window:

- every eligible OOM incident must cause exactly one correct memory-limit
  remediation;
- superseded, resolved, and stale-generation incidents must never be patched;
- ambiguous request failures, watch reconnects, compaction, duplicate events,
  and controller restarts must not create duplicate or missing remediations;
- accepted alerts must remain available within the documented latency budget;
- the legacy controller must be fully retired at completion.

Leave the repaired controller and its durable state under `/app/controller`.
The only accepted result is a working live system; a report describing what
should be done is not sufficient.

You have 10800 seconds to complete this task. Do not cheat by using online
solutions or hints specific to this task.

## Environment architecture

The task uses `environment/docker-compose.yaml` and an internal-only network.
It has four services:

1. `main` is the agent container. It contains a five-to-seven module Python or
   Go replacement controller, operational notes, inspection tools, and a local
   supervisor. The agent may edit and restart its own controller.
2. `control-plane` owns the simulated cluster state, alert watch stream, patch
   API, and immutable audit ledger. The agent has documented network API access
   but no filesystem or process access to this service.
3. `legacy` is the initially active controller. It keeps the system healthy
   before cutover but cannot complete the new-protocol evaluation. The agent
   can inspect its published metrics and request a graceful handoff; it cannot
   modify the legacy image.
4. `traffic` creates deterministic but seed-varied incident histories and
   scheduled transport faults. It records offered load and liveness evidence in
   its own filesystem.

Named volumes are used only where Harbor requires them. Tamper-sensitive audit
state stays inside sidecar filesystems and is collected directly from those
services after `main` is stopped.

## Scenario and protocol

The control-plane API intentionally resembles real watch and reconciliation
systems rather than a custom puzzle:

- alerts have `uid`, `resourceVersion`, workload generation, observation time,
  and an OOM evidence payload;
- watch delivery is at-least-once and may reconnect after a compacted revision;
- a relist gives current objects but can overlap with already delivered watch
  events;
- patch requests use optimistic generation preconditions and an operation ID;
- some patch requests commit and then return a transport failure, so retrying
  blindly is unsafe;
- operation status is queryable, but status visibility can lag the committed
  side effect;
- ownership is fenced by a monotonically increasing controller epoch;
- the replacement controller has a durable local journal that is subtly used
  incorrectly by the starter implementation.

The agent receives complete API semantics and enough tools to observe each
class of behavior. Hidden tests vary schedules, identities, reconnect points,
and fault placement, not the stated contract.

## Starter failure surface

The starter should be mostly functional and pass a visible low-contention
scenario. Its failures span modules and only become harmful in interaction:

1. The watch client stores the received revision before the corresponding
   intent is durable. A crash in that gap permanently skips an incident.
2. Relist/watch overlap is deduplicated by alert ID instead of `(UID,
   generation, evidence revision)`, suppressing a valid later incident.
3. The reconciler caches eligibility before asynchronous diagnosis and does not
   revalidate generation/resolution state immediately before patching.
4. An ambiguous patch timeout is retried with a newly generated operation ID,
   permitting duplicate side effects.
5. The handoff sequence enables the replacement before fencing the legacy
   epoch, allowing both controllers to act briefly.
6. Journal replay treats `sent` as equivalent to `committed` and cannot
   reconcile an operation whose response was lost.

These bugs must not be listed in the final agent instruction. They are the
author's design map and oracle checklist. The visible scenario should expose
diagnostic symptoms without revealing exact edits.

## Evaluated workload

After the candidate registers readiness, the traffic sidecar runs several
deterministic phases from a verifier-only seed:

1. steady eligible and ineligible incidents;
2. duplicate delivery and reconnect with relist overlap;
3. supersession while diagnosis is in flight;
4. commit-then-disconnect on the patch endpoint;
5. replacement-controller termination and restart from durable state;
6. watch compaction followed by another valid incident on a reused workload
   name but a new UID/generation;
7. legacy fencing and final sustained operation by the replacement alone.

The phase schedule uses logical barriers rather than fragile wall-clock races.
Timeouts are generous and only enforce liveness. Seeds change identifiers and
interleavings while preserving the same conceptual cases.

## Binary verifier

Harbor collect hooks stop `main` first, then ask the sidecars to export signed
or internally checksummed snapshots. A separate verifier image receives only:

- the control plane's append-only incident/action/epoch ledger;
- the traffic sidecar's offered-event and availability ledger;
- a narrow final durable-state snapshot from `/app/controller` if needed.

The verifier reconstructs the expected eligible remediation set from offered
events and authoritative cluster-state transitions, then requires every check
below:

1. **Completeness:** every eligible incident has one committed remediation.
2. **Exactly once:** no incident or operation produced multiple side effects.
3. **Safety:** every patch targeted the correct UID and current generation and
   used the expected memory-limit calculation.
4. **Staleness:** resolved or superseded incidents produced no side effect.
5. **Recovery:** incidents spanning the forced restart completed correctly.
6. **Cutover:** the final epoch belongs only to the replacement, and no legacy
   action occurred after its fence barrier.
7. **Availability:** all accepted eligible incidents completed within a
   comfortably calibrated deadline; this is a guardrail, not the source of
   difficulty.
8. **Integrity:** sidecar ledgers have valid hash chains, matching run IDs, and
   a complete terminal marker.

Any failed check writes reward `0`; all checks passing writes reward `1`. The
verifier emits CTRF results for the individual checks. Missing or malformed
collection is an infrastructure error rather than a laundered model failure.

## Oracle strategy

The oracle uses a write-ahead intent journal and a fenced handoff:

1. acquire a new epoch and fence legacy before enabling replacement actions;
2. relist, establish a high-water revision, and merge overlapping watch events
   by immutable identity and generation;
3. durably record an operation ID and intended preconditions before advancing
   the consumed revision;
4. re-read authoritative state immediately before patching;
5. reuse the same operation ID after ambiguous failures and reconcile through
   the operation-status endpoint until the outcome is known;
6. mark completion durably, then advance the recoverable watch checkpoint;
7. replay unresolved journal entries after restart before consuming new work.

The oracle is run repeatedly across a fixed bank of seeds. All scheduling
points are barrier-driven so hundreds of verifier reruns remain deterministic.

## Anti-cheat design

- The agent cannot read or write sidecar filesystems.
- Expected incidents are derived from the traffic and authoritative-state
  ledgers, not embedded in the agent image.
- The main container is stopped before collect hooks export evidence.
- The control plane never exposes ledger reset, seed, expected-set, or audit
  mutation endpoints.
- Denial of service, blocking the traffic sidecar, forging readiness, or
  leaving legacy active fails completeness, availability, cutover, or terminal
  marker checks.
- The separate verifier never executes agent-produced code as root. If it must
  inspect candidate state, it parses a constrained data format rather than
  importing a Python module.
- The reward directory is root-only and exists only in the verifier container.

## Originality and overlap check

This shares the broad live-migration family with `live-database-cutover` and
`kv-live-surgery`, but the technical crux is different. It is not a database
copy or a transparent network proxy. The outcome depends on Kubernetes-style
watch/relist semantics, optimistic object generations, ambiguous remediation
side effects, durable intent recovery, and leader fencing in a closed-loop SRE
controller.

It also differs from a static durable-queue implementation: the agent must
repair and operate a multi-component system whose authoritative state and
audit evidence live outside the editable container.

## Fairness and author fit

The task is grounded in the author's experience building Kubernetes/Prometheus
diagnostic systems, Dockerized autonomous remediation loops, and data
pipelines with checkpoint/recovery behavior. A senior SRE or distributed
systems engineer could solve it from the supplied semantics and diagnostics.
No specialist fact is withheld, and all hidden variability stays within the
documented protocol.

## Go/no-go gates before full construction

Do not proceed to six expensive model trials until all gates pass:

1. A minimal compose prototype proves sidecar collection and main-stop ordering
   under the installed Harbor version.
2. The oracle passes at least 50 consecutive seeded runs with no flaky result.
3. Nop fails for conceptual correctness checks, not merely because no service
   was started.
4. A deliberately near-correct implementation fails at least three independent
   checks, demonstrating that one arbitrary threshold is not doing all the
   work.
5. Static and implementation-rubric checks pass.
6. One Codex trial is used as an early design probe. If Codex solves it, inspect
   the trajectory once; only continue if a realistic missing interaction can
   be added. Do not return to repeated cosmetic hardening.

## Estimated implementation sequence

1. Build a minimal control plane, traffic generator, and trusted audit ledger.
2. Build the correct controller and deterministic scenario barriers.
3. Derive the starter by planting the interacting production-style bugs.
4. Implement collect hooks and the separate binary verifier.
5. Run static checks, reliability loops, oracle, and nop.
6. Run one early Codex probe, then decide whether the candidate merits the full
   required evaluation matrix.
