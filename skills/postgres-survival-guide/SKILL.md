---
name: postgres-survival-guide
description: "Operational PostgreSQL guidance for schemas, query planning, indexing, zero-downtime migrations, connection pooling, autovacuum/bloat, partitioning, FOR UPDATE SKIP LOCKED job queues, and safe backfills. Use when designing schemas/queries, writing migrations, or diagnosing slow queries, locks, bloat, or connection saturation."
---

# Postgres Survival Guide

Operational PostgreSQL playbook. Use the bundled scripts instead of eyeballing SQL.

## Bundled Scripts

- **`uv run scripts/check_migration_safety.py <file.sql> [--json]`** — Static regex check for blocking DDL (`CREATE INDEX`/`REINDEX` without `CONCURRENTLY`, `CONCURRENTLY` inside a transaction block, `ADD CONSTRAINT` without `NOT VALID`, `ALTER COLUMN ... TYPE`, `ADD COLUMN ... NOT NULL` without default, `DROP COLUMN`/`DROP TABLE`, `VACUUM FULL`). Exit `0` = clean, `1` = findings, `2` = invocation error. Run on every migration before presenting/applying; still test on production-sized data.
- **`scripts/pg_health_checks.sql`** — Read-only diagnostic queries for autovacuum lag, XID wraparound age, table/index bloat, lock contention, connection saturation, and seq-scan hotspots. Run sections via `psql`.

## 1. Schema & Queries

- Every table needs a primary key (`BIGINT GENERATED ALWAYS AS IDENTITY` or `UUID`). Always use `timestamptz`, never bare `timestamp`.
- Evolve schemas iteratively; add `ON DELETE CASCADE` FKs on low-volume tables where referential integrity outweighs delete cost.
- **Read model**: Postgres either hits an index/PK/unique constraint or does a sequential scan. Seq scans are cheap under ~20k rows; above that, index filter and join keys.
- **List queries (`WHERE x = ... ORDER BY y LIMIT n`)**: Use a composite index with filter columns first and the `ORDER BY` column last, matching sort direction (`ASC`/`DESC`) across multi-column orders.

## 2. Writes & Transactions

- Keep transactions short; **never** make external network/HTTP calls inside a transaction.
- Narrow `UPDATE`/`DELETE` predicates to lock as few rows as possible.
- **Always use `CREATE INDEX CONCURRENTLY`** on live tables—plain `CREATE INDEX` blocks concurrent writes.
- Batch writes into fewer round trips (e.g., `pgx` `SendBatch`) for ~10x write throughput gains.

## 3. Zero-Downtime Migrations

- Prefer additive changes (add columns/tables) over destructive drops/renames.
- Wrap DDL in transactions for atomic rollback—**except** `CONCURRENTLY` statements, which cannot run inside a transaction block.
- Avoid heavy `ALTER TABLE` locks:
  - Add `CHECK`/`FOREIGN KEY` constraints with `NOT VALID`, then run `VALIDATE CONSTRAINT` separately.
  - Avoid `ADD COLUMN ... NOT NULL` with no default; add nullable or with a constant default, backfill, then enforce `NOT NULL` (via a `NOT VALID` check constraint + validate).
- Always run `uv run scripts/check_migration_safety.py <file.sql>`.

## 4. Connections

- Never open a DB connection per request. Use a pooler (`pgbouncer` externally or in-process like `pgxpool`) sized safely below `max_connections`.

## 5. Query Planner

- Plans depend on `ANALYZE` statistics; after bulk loads or schema changes, run `ANALYZE` before blaming queries.
- Diagnose slow queries with:
  ```sql
  EXPLAIN (ANALYZE, COSTS, VERBOSE, BUFFERS, FORMAT JSON) <query>;
  ```
  Visualize JSON plans at `explain.dalibo.com`.
- Fix underlying stats/indexes instead of brittle query hints. A seq scan with an index present may be planner-optimal (small table or low selectivity); if genuinely wrong on huge tables, consider partitioning.

## 6. Autovacuum & Bloat

- Autovacuum reclaims dead tuples from `UPDATE`/`DELETE` and advances `datfrozenxid`.
- Watch (`pg_health_checks.sql` §1): autovacuum workers running >~1 hour on non-huge tables, rising dead-tuple ratios with stale `last_autovacuum`, or growing `age(datfrozenxid)` (XID wraparound halts all writes—hard outage).
- **Table bloat** (partially full 8 KB pages): tune per-table autovacuum thresholds proactively; reclaim online with `pg_repack` (or native `REPACK ... CONCURRENTLY` in Postgres 19+).
- **Index bloat**: rebuild with `REINDEX INDEX CONCURRENTLY <name>`.

## 7. Production Patterns

- **Job queues**: Use `FOR UPDATE SKIP LOCKED` to claim rows concurrently without blocking other workers.
- **Partitioning**: Range/hash partition large time-series/event tables so autovacuum scales per partition and expiry is instant `DROP TABLE`. Verify partition pruning in `EXPLAIN`.
- **Zero-downtime large-table migration**: (1) create new table/columns, (2) add a trigger mirroring new writes, (3) backfill old rows in small non-blocking batches, (4) ensure idempotency via PK uniqueness (`ON CONFLICT DO NOTHING`), (5) cut over reads once caught up.

## Thresholds & Tools

| Signal | Rule of Thumb |
|---|---|
| Seq scan essentially free | < ~20,000 rows |
| Suspicious autovacuum duration | > ~1 hour |
| Batched writes throughput gain | ~10x |
| Page size | 8 KB |

Tools: `explain.dalibo.com` (plan viewer), `pgbouncer`/`pgxpool` (pooling), `pg_repack` (online bloat cleanup), `sqlc` / Prisma `TypedSQL` (typed raw SQL).
