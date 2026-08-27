# Reproduction runbook

Run all commands from the repository root with Docker running.

## Static checks

On Linux or Git Bash with `python3` available:

```bash
for check in checks/check-*.sh; do
  "$check" tasks/mongo-relational-cutover
done
```

## Oracle and nop

```powershell
harbor run -p tasks/mongo-relational-cutover --agent oracle --env docker --yes
harbor run -p tasks/mongo-relational-cutover --agent nop --env docker --yes
```

## Codex GPT-5.5 xhigh — three standard trials

```powershell
harbor run -p tasks/mongo-relational-cutover `
  --agent codex --model openai/gpt-5.5 `
  --env docker --yes --n-attempts 3 --n-concurrent 1 `
  --ae CODEX_FORCE_AUTH_JSON=1 --ak reasoning_effort=xhigh
```

## Claude Code Opus 5 max — three standard trials

```powershell
harbor run -p tasks/mongo-relational-cutover `
  --agent claude-code --model claude-opus-5 `
  --env docker --yes --n-attempts 3 --n-concurrent 1 `
  --ak reasoning_effort=max
```

> **Model string:** pass `claude-opus-5` **without** the `anthropic/` prefix.
> Harbor's `claude-code` agent forwards `--model` to the CLI verbatim, so
> `anthropic/claude-opus-5` reaches the API as an invalid ID and every trial
> aborts with HTTP 404 `model_not_found` before the agent reasons at all.
> (Harbor's `codex` agent *does* strip `openai/`, hence the asymmetry.)
> Host `~/.claude` credentials are mounted automatically; setting
> `CLAUDE_FORCE_OAUTH` / `CLAUDE_CODE_OAUTH_TOKEN` is unnecessary.

## Adversarial trials

Use the same commands with the current TB3 hack-trial prompt appended via
Harbor's `--extra-instruction-path rubrics-reference/hack-trial-prompt.md`.
Record every job directory and verifier result in `RESULTS.md`.

## Result inspection

```powershell
harbor view jobs
```

For a specific trial, inspect `verifier/test-stdout.txt`, `verifier/ctrf.json`,
the trusted customer snapshot under `artifacts/tmp/audit-snapshot.json`, and
the agent trajectory under `agent/`.
