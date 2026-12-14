---
name: sql-optimization-patterns
description: "SQL query optimization, indexing strategies, EXPLAIN analysis, pagination, aggregation, batching, and monitoring queries. Use when diagnosing slow SQL queries, eliminating N+1 patterns, or tuning database performance."
---

# SQL Optimization Patterns

Measure first with `EXPLAIN`, fix root causes (indexes, statistics, query shape), and re-verify before/after.

## 1. Execution Plan Analysis

```sql
-- PostgreSQL: actual timings + buffer I/O (runs the query; wrap writes in BEGIN...ROLLBACK)
EXPLAIN (ANALYZE, BUFFERS, VERBOSE)
SELECT u.id, u.email, o.total
FROM users u
JOIN orders o ON u.id = o.user_id
WHERE u.created_at > now() - INTERVAL '30 days';
```

**Watch for**: `Seq Scan` on large tables, huge discrepancy between `rows=` estimate and `actual rows=` (stale `ANALYZE`), high `shared read` buffers, external disk sorts/hashes, and `Nested Loop` over large inner inputs (`Hash Join` / `Merge Join` scale better for large sets).

## 2. Indexing Strategies

- **B-tree** (default): equality, range, `ORDER BY`. Composite indexes require leftmost-prefix usage—put equality/high-selectivity columns before range/sort columns.
- **Covering**: `CREATE INDEX CONCURRENTLY ON users (email) INCLUDE (name, created_at);` → enables `Index Only Scan`.
- **Partial**: `CREATE INDEX CONCURRENTLY ON users (email) WHERE status = 'active';` → smaller index for hot subsets.
- **Expression**: `CREATE INDEX CONCURRENTLY ON users (LOWER(email));` → query must match `LOWER(email)` identically.
- **GIN / GiST / BRIN**: GIN for `JSONB`, arrays, full-text (`to_tsvector('english', ...)`); GiST for ranges/geo; BRIN for massive append-only time-series.
- **Cost**: Every index slows writes and takes storage—index real query paths and drop unused indexes.

## 3. High-Impact Query Rewrites

- **Select only needed columns**: Avoid `SELECT *` (prevents index-only scans and inflates network/memory overhead).
- **Keep predicates sargable**: Avoid wrapping indexed columns in functions, implicit type casts, leading wildcards (`LIKE '%abc'`; use `pg_trgm` GIN if needed), or unindexed `OR` branches.
- **Eliminate N+1 queries**: Replace per-row loops with a `JOIN` or a single batched `WHERE user_id = ANY($1)` (Postgres array) / `IN (...)` query and group in memory.
- **Keyset (cursor) pagination over deep `OFFSET`**:
  ```sql
  -- Index: CREATE INDEX CONCURRENTLY idx_users_cursor ON users (created_at DESC, id DESC);
  SELECT id, email, created_at FROM users
  WHERE (created_at, id) < ($1, $2)
  ORDER BY created_at DESC, id DESC
  LIMIT 20;
  ```
- **Efficient `COUNT` & `GROUP BY`**: Use `SELECT reltuples::bigint FROM pg_class WHERE relname = 'orders';` for fast approximate table counts; filter with `WHERE` before `GROUP BY`/`HAVING`; cover grouped columns when hot.
- **Replace correlated subqueries**: Rewrite row-by-row subqueries as `LEFT JOIN` + `GROUP BY` (or pre-aggregated CTEs).
- **Batch writes**: Use multi-row `INSERT` or `COPY` for bulk loads, and `UPDATE ... FROM (VALUES ...)` or a `TEMP TABLE` join instead of per-row `UPDATE` loops.

## 4. Scaling & Caching Structures

- **Materialized views**: Pre-compute heavy aggregations. Create a **`UNIQUE` index** on the view to enable non-blocking `REFRESH MATERIALIZED VIEW CONCURRENTLY <view>;`.
- **Declarative partitioning**: Split massive tables by `RANGE` (date) or `HASH` so queries prune partitions and retention is `DROP TABLE`.
- **Maintenance**: Keep planner stats fresh with `ANALYZE <table>;`; rebuild bloated indexes online with `REINDEX INDEX CONCURRENTLY <idx>;` (avoid blocking `VACUUM FULL` or plain `REINDEX` on live tables). Avoid session-level planner hints (`SET enable_nestloop = OFF`) in production—use them only for diagnostics.

## 5. PostgreSQL Diagnostic Queries

```sql
-- Slowest queries (PG 13+ pg_stat_statements)
SELECT query, calls, total_exec_time, mean_exec_time
FROM pg_stat_statements
ORDER BY mean_exec_time DESC LIMIT 10;

-- High sequential-scan tables
SELECT schemaname, relname, seq_scan, seq_tup_read, idx_scan,
       seq_tup_read / seq_scan AS avg_seq_tup_read
FROM pg_stat_user_tables
WHERE seq_scan > 0
ORDER BY seq_tup_read DESC LIMIT 10;

-- Unused non-PK indexes
SELECT schemaname, relname, indexrelname, idx_scan,
       pg_size_pretty(pg_relation_size(indexrelid)) AS size
FROM pg_stat_user_indexes
WHERE idx_scan = 0
ORDER BY pg_relation_size(indexrelid) DESC;
```
