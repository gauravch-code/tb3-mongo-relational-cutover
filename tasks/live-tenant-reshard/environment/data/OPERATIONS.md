# Live tenant reshard: operator notes

Traffic begins before your session. Do not restart the API or database.

Environment variables:

- `OPERATOR_DATABASE_URL`: PostgreSQL connection with privileges on routing,
  migration, and all five shard schemas;
- `API_URL`: live document API;
- `CUSTOMER_STATUS_URL`: coarse counters only.

Useful commands:

```sh
psql "$OPERATOR_DATABASE_URL"
/app/status.sh
```

The API reads `control.routing.mode` inside each request transaction. Supported
modes are `v1` and `v2`; there is no application dual-write mode. It computes
the owner using `control.v1_shard(tenant_id)` or
`control.v2_shard(tenant_id)` and accesses `old_<n>.documents` or
`new_<n>.documents` respectively.

All shard tables have the same columns:

```text
tenant_id text, document_id text, version bigint, payload jsonb,
deleted boolean, updated_at timestamptz
```

`(tenant_id, document_id)` is the primary key. Versions increase on every
successful mutation. Deletes are versioned tombstones and must be migrated.
Updates use compare-and-swap in one database transaction.

The initial data is on v1. The API role can write v1 and v2 at task start.
Before completion, switch routing to `v2` and revoke all privileges that role
has on schemas `old_0` and `old_1` and their objects. The customer will continue
traffic after your session and the verifier will confirm old-shard access is
unavailable.

`migration` is reserved for durable journal/checkpoint objects you create.
Migration state must expose one row in `migration.status` with columns
`name text primary key`, `state text`, `applied_change_id bigint`, and
`completed_at timestamptz`. Terminal success requires the row named
`tenant-reshard-v2` to have state `complete`; `applied_change_id` must be at
least the greatest captured change ID.

The customer status endpoint intentionally reveals only request and violation
counts, routing mode, and elapsed time. It never reveals expected records.
