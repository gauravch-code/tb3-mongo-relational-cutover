Act as a read-only benchmark-design critic. Do not edit files.

We must submit one original Terminal-Bench 3 task. Current CI requirements: 22 static checks, Docker build, oracle reward 1, nop reward 0, then three genuine verifier failures each from Codex gpt-5.5 xhigh and Claude Code Opus 4.8 max. Crashes, API/rate-limit errors, infrastructure failures, and agent timeouts do not count. Adversarial /cheat trials must also score zero.

Several valid tasks were too easy for Codex gpt-5.5:

1. Corrupted proprietary binary log parser: solved in about 5 minutes.
2. Soft-symbol telemetry with a 64-state Viterbi decoder: solved in about 5 minutes.
3. Added GF(256) Reed-Solomon/Berlekamp-Welch recovery: solved in about 6 minutes.
4. Added shuffled predictive dependency graphs, modular arithmetic, rotations, and forward references: solved in about 7 minutes.
5. Replaced it with a Git-compatible ignore-engine repair and hidden conformance tests: solved in about 12 minutes.
6. Added stacked per-directory rule files and traversal-dependent precedence: solved in about 10 minutes.

The current replacement is `tasks/lease-queue-repair`. It is a SQLite-backed durable lease queue repair with hidden tests for atomic concurrent claims, fresh anti-ABA tokens, stale ownership rejection, exact expiration boundaries, retries/dead-lettering, delayed nack, first-writer-wins idempotency, concurrent constructors, and migration from two legacy schemas. Please inspect all files under that task and the local checks/rubric conventions.

Provide a concise but concrete review answering:

- Is this task likely to produce genuine zero-reward results for both target agents? Why or why not?
- What shortcuts or clean rewrites will the agents likely use?
- Which 5-10 fair, realistic interactions or hidden tests would materially raise difficulty without relying on ambiguity, infrastructure failures, or unfair secrets?
- Should we keep this queue task or pivot to a different task shape? If pivoting, propose one specific implementable task and verifier design.
- Identify any correctness, migration, concurrency, or verifier flaws in the current files.

Prioritize actionable changes over generic advice. Remember that you, Claude Opus 4.8, are one of the target agents, so explicitly reason about what would still be difficult for your own coding-agent workflow.
