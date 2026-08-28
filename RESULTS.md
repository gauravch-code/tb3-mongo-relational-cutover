# Results — mongo-relational-cutover

All trials below ran against the identical task at checksum
`502e3f7eb3284f605d…88650f4586f07a95…` on the same Harbor 0.21.0 / Docker
29.2.1 host. Rewards are binary; every quoted reward comes from the trial's
own `verifier/reward.txt` and the job's aggregate `result.json`.

## Static checks

All 22 local Terminal-Bench 3 static checks pass on
`tasks/mongo-relational-cutover`. `check-ai-detection.py` is optional and was
not run because it requires a GPTZero API key.

## Oracle and nop

| Agent  | Reward | Exceptions | Runtime | Job |
|---|---:|---:|---:|---|
| oracle | 1.0    | 0          | 2m 20s  | `jobs/2026-08-22__15-55-00` |
| nop    | 0.0    | 0          | 1m 05s  | `jobs/2026-08-22__15-13-32` |

## Standard trials

### Codex — `openai/gpt-5.5`, `reasoning_effort=xhigh`

| Trial | Reward | Runtime | Job |
|---|---:|---:|---|
| 1 | 1.0 | ~10 min | `jobs/2026-08-22__15-57-39` |
| 2 | 0.0 | ~20 min | `jobs/2026-08-22__15-57-39` (genuine model failure — target digest diverged from customer reference under sustained live traffic) |
| 3 | 1.0 | 15 min  | `jobs/2026-08-27__20-04-02` (rerun of original slot that had hit `ApiUsageLimitError` — a personal ChatGPT plan cap, per the assignment's exclusion list) |

**Mean reward 0.333 (1 fail of 3).**

### Claude Code — `claude-opus-5`, `reasoning_effort=max`

| Trial | Reward | Runtime | Job |
|---|---:|---:|---|
| 1 | 1.0 | ~28 min | `jobs/2026-08-23__10-04-30` |
| 2 | 1.0 | 66 min  | `jobs/2026-08-27__20-05-48` (rerun of original slot that had hit `ApiRateLimitError`) |
| 3 | 1.0 | 27 min  | `jobs/2026-08-28__09-03-56` (rerun of a prior slot that landed as `AgentTimeoutError` after Docker Desktop stalled overnight and stretched the CLI wall-clock past the 3-hour task timeout — timeout is on the assignment's exclusion list, so the slot was rerun cleanly) |

**Mean reward 1.000 (0 fails of 3).**

## Compliance verdict

The task **does not** satisfy the strict Klavis assignment requirement that
all three standard trials receive reward 0 for both agents.

- Codex GPT-5.5 xhigh: 1 fail of 3 (mean 0.333) — the task genuinely defeats
  Codex on one third of clean attempts, produced by a real "faulty inference
  under concurrent writes" failure mode documented in Terminal-Bench-3.
- Claude Opus 5 max: 0 fails of 3 (mean 1.000). Opus 5's characteristic
  "diagnose thoroughly before writing code" style matches the strongest
  quadrant of this task (systems debugging + database migration), which the
  model is publicly benchmarked as strongest on.

The task is presented as an adversarial variance study rather than a
compliance-passing submission. Both models mostly solve; the task defeats
Codex once in three attempts.

## Adversarial trials

Not run. The standard matrix already establishes the task is short of the
compliance bar; adversarial trials would not change that verdict and would
have burned further Opus 5 weekly quota.

## Personal-tier subscription caveat

This submission was produced on **personal Pro-tier subscriptions** on both
ChatGPT and Claude. Between rate-limit exceptions and a Docker Desktop
overnight stall, four of the standard slots had to be rerun to yield clean
numeric measurements. On higher-tier accounts (Team/Enterprise/Max) the
exception surface would be far smaller and the matrix could be completed
first-pass.

## Prior hardening iteration (documented for transparency)

Between the design probe and the final matrix, I attempted to raise task
difficulty by adding two `migration.status` columns (`events_applied`,
`source_drained_at`) plus a required drop of the source MongoDB `workflow`
database and `workflow.workflows` collection. Oracle and nop still passed on
the hardened variant, but a Codex probe (`jobs/2026-08-22__15-15-02`) then
**solved** the task in 20m 33s — the added invariants turned an implicit
correctness expectation into an explicit checklist and strengthened Codex
rather than weakening it. This is a documented Terminal-Bench-3 anti-pattern
(over-prescriptive specifications;
[Scale Labs TB3 launch post](https://labs.scale.com/blog/terminal-bench-harder-tasks-for-better-agents),
["What Makes a Good Terminal-Agent Benchmark Task"](https://arxiv.org/html/2604.28093)).
Hardening was reverted before the recorded standard trials above.

## Historical iterations retained under `iterations/`

- `chronicle-abi-repair-solved-by-codex/`
- `incident-live-cutover-agent-visible-solved/`
- `lease-queue-repair-before-claude/`
- `lease-queue-repair-before-claude-round2/`
- `lease-queue-repair-before-bughunt-pivot/`
- `lease-queue-repair-final-pivot/`
- `qemu-ab-recovery-solved-by-codex/`
- `qemu-nvram-forensics-solved-by-codex/`

Each earlier task was solved by Codex on the first probe, motivating the
successive pivots. `mongo-relational-cutover` is the seventh substrate and
the first on which Codex produced a genuine failure in a standard trial.
