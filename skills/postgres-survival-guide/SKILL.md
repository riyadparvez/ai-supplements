---
name: postgres-survival-guide
description: Operational PostgreSQL guidance for scaling from a simple schema to a production database under real write/read load — query planner behavior, indexing and joins, migrations that don't cause downtime, connection pooling, autovacuum and bloat, partitioning, FOR UPDATE SKIP LOCKED job queues, and safe large-table backfills. Use when writing or reviewing schemas/queries, authoring a migration, diagnosing a slow query or lock contention, or investigating autovacuum/bloat/connection issues. Based on Hatchet's Postgres Survival Guide (hatchet.run/blog/postgres-survival-guide).
---

# Postgres Survival Guide

Operational playbook for PostgreSQL, organized from basics to production incidents. Pulls in two bundled scripts — use them, don't just eyeball the SQL.

## Bundled scripts

- **`uv run scripts/check_migration_safety.py <path-to.sql> [--json]`** — static scan of a migration file for blocking DDL patterns (`CREATE INDEX` without `CONCURRENTLY`, `ADD CONSTRAINT` without `NOT VALID`, `ALTER COLUMN ... TYPE`, `ADD COLUMN ... NOT NULL` with no default, `DROP COLUMN`/`DROP TABLE`, `VACUUM FULL`, `CONCURRENTLY` inside a transaction block). Exit code `0` = clean, `1` = findings. Run this on every migration before presenting or applying it — heuristic regex-based, not a substitute for testing against a production-sized copy of the table.
- **`scripts/pg_health_checks.sql`** — read-only diagnostic queries for autovacuum lag, transaction ID wraparound age, table/index bloat, active lock contention, connection saturation, and sequential-scan hotspots. Run the relevant section via `psql -f` (or paste into `mcp__postgres__query` if available) when diagnosing a production issue.

## 1. Schema and queries

- Build the schema iteratively; don't try to fully normalize upfront. Think about high-read/write columns and common filters as you go.
- Every table needs a primary key. Prefer an identity column (`BIGINT GENERATED ALWAYS AS IDENTITY`) or a built-in `UUID`; use `timestamptz`, never bare `timestamp`.
- Use foreign keys with `ON DELETE CASCADE` for low-volume tables where referential consistency matters more than delete performance.
- Mental model for reads: **Postgres either finds a row very quickly (via an index, unique constraint, or primary key lookup), or it reads every row in a sequential scan.** There's rarely an in-between. Seq scans are fine on tables under ~20,000 rows; past that, an unindexed filter column becomes a real cost.
- Joins: put the join key in the primary key or an index — same rule as `WHERE` filters.
- For list queries (`WHERE x = ... ORDER BY y LIMIT n`) on large tables, use a **compound index** with the filter columns first and the `ORDER BY` column last, sorted in the same direction as the query (Postgres btrees scan in both directions, so `ASC`/`DESC` alignment matters for compound indexes specifically).

## 2. Writes and transactions

- Keep transactions short. Never make an external service call (HTTP request, etc.) inside a transaction — it holds locks and connections open for the duration of that call.
- Minimize the number of rows locked by an `UPDATE`/`DELETE` at once; prefer narrow, targeted predicates over broad batch updates in a single statement.
- **Always use `CREATE INDEX CONCURRENTLY`** when adding an index to an existing table with real traffic. A plain `CREATE INDEX` takes a lock that blocks concurrent inserts/updates for as long as the build takes.
- Batch writes into fewer round trips (e.g. `pgx` `SendBatch` in Go — send many statements as one implicit-transaction batch instead of one round trip per statement). This alone can multiply write throughput roughly 10x by eliminating per-statement network overhead.

## 3. Migrations

- Prefer additive migrations (add column/table) over destructive ones (drop/rename) — easier to roll back, and safe to deploy ahead of the code that uses them.
- Wrap migrations in a transaction where possible, so a failure rolls back cleanly — except statements that use `CONCURRENTLY`, which **cannot** run inside a transaction block at all.
- Treat every `ALTER TABLE` as a potential lock. In particular:
  - Adding a `CHECK` or `FOREIGN KEY` constraint to a large table scans and locks the whole table to validate existing rows — unless you add it `NOT VALID` and run `VALIDATE CONSTRAINT` as a separate statement afterward (which takes a much lighter lock).
  - Adding a `NOT NULL` column with no default blocks until every row has a value; add it nullable (or with a constant default), backfill, then enforce `NOT NULL` afterward.
- Run `uv run scripts/check_migration_safety.py <file>.sql` on the migration before applying it — it flags exactly these patterns.

## 4. Connections

- Connections are expensive in CPU and memory; don't open one per request.
- Prefer long-lived, pooled connections: an external pooler like **pgbouncer**, or an in-process pool like **pgxpool** (Go). Size the pool well below `max_connections`, and check current saturation with the connections query in `pg_health_checks.sql`.

## 5. The query planner

- The query planner is "the leakiest of abstractions" — it decides how to execute a query based on table statistics gathered by `ANALYZE` (which also runs as part of autovacuum). Stale statistics after a bulk load or schema change can produce a bad plan; running `ANALYZE` manually can fix it immediately.
- To debug a slow query, run:
  ```sql
  EXPLAIN (ANALYZE, COSTS, VERBOSE, BUFFERS, FORMAT JSON)
  <your query>;
  ```
  Paste the JSON output into explain.dalibo.com to visualize it.
- The more a query is micro-optimized (query hints, forced index usage, restructuring for a specific plan), the more fragile it becomes if the planner's row-count estimates shift and it picks a different plan later. Prefer fixing the underlying statistics/indexing over fighting the planner directly.
- A sequential scan despite an available index isn't necessarily a bug — the planner may correctly estimate the index lookup as more expensive than a seq scan (common on small-to-medium tables, or when a filter matches a large fraction of rows). If it's genuinely wrong on a large table, consider partitioning rather than forcing plan choice.

## 6. Autovacuum and bloat

- Autovacuum reclaims **dead tuples** — old row versions left behind by `UPDATE`/`DELETE` that are no longer visible to any active transaction — and advances the table's transaction ID horizon.
- Warning signs to check (see `pg_health_checks.sql` §1):
  - An autovacuum worker running longer than ~1 hour on a table that isn't huge.
  - A high or growing dead-tuple ratio on a high-write table with no recent `last_autovacuum`.
  - Growing `age(datfrozenxid)` — left unchecked, this leads to **transaction ID wraparound**, which forces Postgres to stop accepting writes until it's resolved. This is a full outage, not a slow-degradation problem, so catch it early rather than reactively.
- Other bloat types:
  - **Table bloat** — partially-filled 8KB pages left on disk after updates/deletes. Best prevented with good autovacuum tuning (more aggressive vacuum thresholds on high-churn tables) before it accumulates; once it has, use `pg_repack` to reclaim space without a long exclusive lock (Postgres 19 adds `REPACK ... CONCURRENTLY` natively).
  - **Index bloat** — reclaim with `REINDEX INDEX CONCURRENTLY <name>` (never plain `REINDEX` on a live table — see the migration section).

## 7. Advanced patterns

- **`FOR UPDATE SKIP LOCKED`** — reserve a row for the current transaction without blocking other transactions trying to claim a different row. This is the core primitive behind single-query job/task queues (claim the next unclaimed row, process it, mark it done) and lease-based coordination across multiple app instances, without needing an external queue.
- **Partitioning** — split a large table by a value range (commonly a timestamp or a hash). For time-series/event data this gives independent autovacuum per partition (so vacuum work scales with partition size, not total table size) and near-instant data expiry (`DROP` a partition instead of a row-by-row `DELETE`). Trade-off: if the planner fails to prune partitions for a given query, that query pays overhead scanning partitions it didn't need to (this has been improving across recent Postgres versions).
- **Migrating a large table without downtime** — a single multi-hour transaction to copy rows both blocks autovacuum for that duration and risks new writes landing only in the old table. Instead:
  1. Create the new table/column structure.
  2. Add a trigger so new writes to the old table are mirrored to the new one going forward.
  3. Backfill existing rows in small batches, outside any single long-running transaction.
  4. Rely on the primary key's uniqueness constraint to make batches idempotent/safe to retry without duplicating rows.
  5. Cut over reads once the backfill catches up to the trigger-driven writes.

## Quick reference: numbers worth remembering

| Signal | Threshold |
|---|---|
| Seq scan is essentially free | table has < ~20,000 rows |
| Autovacuum worker running suspiciously long | > ~1 hour |
| Write throughput gain from batching statements | ~10x |
| Postgres page size | 8 KB |

## Tools

- `explain.dalibo.com` — paste `EXPLAIN (FORMAT JSON)` output for a visual plan breakdown.
- `pgbouncer` / `pgxpool` — connection pooling.
- `pg_repack` — online table bloat reclamation.
- Prisma `TypedSQL` / `sqlc` (Go) — keep raw SQL as the source of truth while still getting typed results, so dropping to raw SQL for a hand-tuned query doesn't mean losing type safety.
