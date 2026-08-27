# Durable lease queue repair specification

`/app/lease_queue.py` is a SQLite-backed work queue used by multiple worker processes. The basic single-worker path works, but an audit found race, retry, stale-token, idempotency, and migration defects. Repair the module while preserving the `Job` dataclass and `LeaseQueue` public methods.

Only the Python standard library may be used. Queue instances in different threads or processes may point to the same database. Every mutating operation must be crash-atomic and safe under concurrent callers. Using SQLite transactions and a separate connection per operation is expected.

## Job states and ordering

States are `ready`, `leased`, `done`, and `dead`.

Ready jobs are claimable when `available_at <= now`. Claims are ordered by:

1. higher `priority` first;
2. lower `available_at` first;
3. lower numeric `id` first.

A successful claim atomically changes one job to `leased`, increments `attempts`, records the worker, creates a fresh unpredictable lease token, and sets `lease_until = now + lease_seconds`. Every successful claim, including a redelivery, must receive a token different from all earlier leases for that job.

`claim_many` applies expiration once and claims up to `limit` jobs in one transaction. It must never return duplicate jobs, and concurrent claimers must receive disjoint sets. `limit == 0` returns an empty list without changing the database.

## Expiration, retry, and dead-letter behavior

A lease is expired when `lease_until <= now`—the boundary is inclusive. Before `claim`, `claim_many`, `renew`, `nack`, or `counts(now=...)` acts, all expired leases must be transitioned atomically:

- if `attempts < max_attempts`, the job becomes `ready`;
- otherwise it becomes `dead`.

Worker, token, and lease deadline are cleared on either transition. A ready row with `attempts >= max_attempts` is also dead and cannot be reclaimed.

`nack` is valid only for the current worker and exact current token on an unexpired lease. It stores `last_error`, clears lease ownership, and either schedules the job ready at `now + delay` or makes it dead when the just-finished attempt reached `max_attempts`. Delay cannot be negative.

## Lease ownership

`ack`, `renew`, and `nack` require all of: matching job ID, `leased` state, current worker, and exact current token. Stale calls return `False` and change nothing. `renew` and `nack` first expire leases at the supplied `now`; therefore they fail at the exact deadline. Renewal sets a new deadline to `now + lease_seconds` without changing the token or attempts. `ack` marks the row done and clears all lease fields.

## Enqueue and idempotency

`enqueue` inserts a ready job and returns its ID. `payload` must be a string, `max_attempts` must be at least one, and an idempotency key may be `None` but not the empty string.

For a non-null idempotency key, all concurrent enqueues with that key return the ID of the first committed row. Later calls do not replace, reset, or update that row—even if payload, priority, delay, state, or retry values differ. At most one row retains each non-null key.

## Validation

Workers must be non-empty strings. Lease duration must be positive. `claim_many` limit and nack delay must be nonnegative. Invalid input raises `ValueError` (or `TypeError` for a non-string payload) before changing state.

## Legacy database migration

Construction must atomically migrate existing databases and set `PRAGMA user_version=3`. IDs, payloads, priority, availability, attempts, retry limits, errors, and the first occurrence of each idempotency key are preserved. Duplicate legacy keys keep the key only on the lowest-ID row.

Legacy v1 rows have columns:

```text
id, payload, priority, available_at, leased_until, worker,
attempts, max_attempts, idempotency_key
```

Legacy v2 rows have the v3 data columns except `state`, plus integer `done` and `dead` flags. They may contain `lease_token`, `lease_until`, and `last_error`.

Migration state precedence is: `done`, then `dead`, then an active-looking row with both worker and deadline becomes `leased`; otherwise an exhausted row becomes `dead`, and the rest become `ready`. A migrated lease lacking a token receives a fresh token. Non-leased rows have worker, token, and deadline cleared. Migration must be idempotent and safe when two constructors race.

## Required verification

Run `python3 /app/public_tests.py`. The separate verifier imports `/app/lease_queue.py` and runs hidden state-machine, migration, and concurrent-claimer tests. Do not replace the API with a fixture-specific answer.
