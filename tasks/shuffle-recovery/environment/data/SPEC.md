# Speculative shuffle commit protocol

`/app/coordinator/run.sh WORKDIR` repairs one job in place and exits zero only
after publishing a complete result. `WORKDIR` contains `job.json`,
`events.jsonl`, `fragments/`, `state/`, and `output/`. Re-running the command
without changing the inputs must leave `output/manifest.json`,
`output/dataset.jsonl`, and `state/checkpoint.json` byte-for-byte unchanged.

All JSON is UTF-8. JSON files use object keys; JSONL files contain one object
per line. Integer range ends are exclusive.

## Job and immutable source identity

`job.json` has this normative schema:

```json
{
  "schema": 1,
  "job_id": "string",
  "required_ranges": [
    {"source_split": "string", "start_offset": 0, "end_offset": 10}
  ]
}
```

Required ranges for one split are disjoint. A source record is uniquely
identified by `(source_split, offset)`. Output partition numbers are mutable
topology labels and never identify source progress.

## Events

Every event has a positive integer `seq`; delivery is at least once, so an
identical event may be repeated. Conflicting events with the same sequence are
invalid inputs. A work directory can contain only the tail newer than a prior
checkpoint; the committed manifest carries the earlier winner ledger.

The event variants are:

```json
{"seq": 1, "kind": "stage_open", "stage_id": "map", "stage_attempt": 0, "topology_epoch": 1}
{"seq": 2, "kind": "stage_revoke", "stage_id": "map", "stage_attempt": 0}
{"seq": 3, "kind": "commit_grant", "stage_id": "map", "stage_attempt": 1,
 "source_split": "s0", "start_offset": 0, "end_offset": 10,
 "attempt_id": "attempt-7", "commit_token": "opaque-token",
 "output_partition": 2, "topology_epoch": 4, "fragment_id": "fragment-7"}
```

For one `stage_id`, opening a higher `stage_attempt` supersedes every lower
attempt, including previously committed output. A `stage_revoke` invalidates
that exact attempt. A logical task is
`(stage_id, stage_attempt, source_split, start_offset, end_offset)`.

The latest `commit_grant` by sequence for a logical task is authoritative. Only
the named worker attempt, token, and fragment may win. A later grant can fence
an earlier speculative winner. Grants in revoked or superseded stage attempts
are invalid. Different source ranges may share or reuse `output_partition` and
`topology_epoch` labels.

## Fragments

`fragments/<fragment_id>.json` has this schema:

```json
{
  "schema": 1,
  "fragment_id": "fragment-7",
  "stage_id": "map",
  "stage_attempt": 1,
  "source_split": "s0",
  "start_offset": 0,
  "end_offset": 10,
  "attempt_id": "attempt-7",
  "commit_token": "opaque-token",
  "rows": [
    {"source_split": "s0", "offset": 0, "value": "transformed-value"}
  ]
}
```

Fragment identity fields must exactly match the authoritative grant. Rows must
cover every integer offset in the grant range exactly once, carry the matching
split, and contain only the three documented fields. A malformed fragment must
never be published. Fragment digests are lowercase SHA-256 of canonical JSON
(sorted keys and separators `,` and `:`) for the complete fragment object.

## Committed outputs and recovery

`output/dataset.jsonl` is the union of rows from all current winners, sorted by
`(source_split, offset)`, serialized as compact canonical JSON. It contains one
record for every offset in `required_ranges` and no other record.

`output/manifest.json` has schema:

```json
{
  "schema": 1,
  "job_id": "string",
  "winners": [
    {"stage_id": "map", "stage_attempt": 1, "source_split": "s0",
     "start_offset": 0, "end_offset": 10, "attempt_id": "attempt-7",
     "commit_token": "opaque-token", "output_partition": 2,
     "topology_epoch": 4, "fragment_id": "fragment-7", "fragment_sha256": "hex"}
  ],
  "coverage": {"s0": [[0, 10]]}
}
```

Winners sort by `(source_split, start_offset, end_offset, stage_id,
stage_attempt)`. Coverage is derived from winners, sorts by start offset, and
merges touching intervals. Overlapping winners are invalid; coverage must
equal the required ranges exactly.

`state/checkpoint.json` contains `schema`, `job_id`, `event_seq`, `coverage`,
and `manifest_sha256`. The digest is SHA-256 of the exact committed manifest
bytes. `event_seq` is the greatest unique event sequence observed across the
prior checkpoint and current event tail.

The evaluator may seed these documented crash states:

- a valid committed manifest and dataset whose checkpoint is absent or behind;
- an unrelated `output/.prepared/manifest.json` from an uncommitted or losing
  attempt;
- a prior committed manifest superseded by a stage retry in the event tail;
- temporary files ending in `.tmp` from an interrupted atomic write.

Only `output/manifest.json` is committed evidence. Prepared and temporary files
are not. Recovery must preserve still-current committed winners, replace those
invalidated by current events, repair the checkpoint from the final committed
manifest, and remove stale prepared/temporary artifacts. Final JSON files must
be written using atomic replacement and file plus parent-directory fsync.
