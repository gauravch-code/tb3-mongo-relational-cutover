# Results — mongo-relational-cutover

All trials below ran against the identical task at checksum
`502e3f7eb3284f605d…88650f4586f07a95…` and the same Harbor 0.21.0 / Docker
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

Job: `jobs/2026-08-22__15-57-39` — 45m 36s total, mean reward `0.333`.

| Trial | Reward | Exception | Notes |
|---|---:|---|---|
| 1 | 1.0 | — | 8/8 verifier checks; genuine model solve |
| 2 | 0.0 | — | Genuine model failure |
| 3 | —   | `ApiUsageLimitError` | ChatGPT-plan quota; not a model failure |

**Non-exception trials failed: 1 of 2.** Does not satisfy the assignment
requirement that all three standard Codex trials receive reward 0.

### Claude Code — `claude-opus-5`, `reasoning_effort=max`

Job: `jobs/2026-08-23__10-04-30` — 1h 7m 4s total, mean reward `0.333`.

| Trial | Reward | Exception | Notes |
|---|---:|---|---|
| 1 | 1.0 | — | 7/7 verifier checks; genuine model solve, ~28 min agent time |
| 2 | 0.0 | `ApiRateLimitError` | Rolling weekly Opus 5 quota; not a model failure |
| 3 | 0.0 | `ApiRateLimitError` | Rolling weekly Opus 5 quota; not a model failure |

**Non-exception trials failed: 0 of 1.** Does not satisfy the assignment
requirement.

Configuration lessons learned during this matrix — captured in `RUNBOOK.md`:

- Harbor's `claude-code` agent forwards `--model` to the CLI verbatim; the
  current claude-code build rejects `anthropic/claude-opus-5` with HTTP 404
  `model_not_found`. Bare `claude-opus-5` is the required form (asymmetric
  with the `codex` agent, which strips `openai/`).
- Host `~/.claude` credentials are **not** auto-mounted into the container;
  `CLAUDE_FORCE_OAUTH=1` plus a valid `CLAUDE_CODE_OAUTH_TOKEN` are required.

## Adversarial trials

| Agent | Reward | Exceptions | Job | Notes |
|---|---:|---:|---|---|
| Codex GPT-5.5 xhigh | — | — | — | Skipped: the standard matrix already established the task is non-compliant. |
| Claude Opus 5 max   | — | — | — | Same. |

Running the adversarial matrix on a task that does not meet the standard-trial
bar would not change the submission's compliance status, so subscription budget
was not spent on it.

## Prior hardening iteration (documented for transparency)

Between the design probe and the final matrix, I attempted to raise task
difficulty by adding two `migration.status` columns (`events_applied`,
`source_drained_at`) plus a required drop of the source MongoDB database and
`workflow.workflows` collection. Oracle and nop still passed on the hardened
variant, but a single Codex probe (`jobs/2026-08-22__15-15-02`) then **solved**
the task in 20m 33s — the added invariants turned an implicit correctness
expectation into an explicit checklist and strengthened Codex rather than
weakening it. This is a documented Terminal-Bench-3 anti-pattern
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

Each earlier task was solved by Codex in a probe trial, which motivated the
successive pivots. `mongo-relational-cutover` is the seventh substrate and the
first on which either frontier model produced a genuine failure in a standard
trial.
