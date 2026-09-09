-- Read-only diagnostic queries for the checks described in SKILL.md.
-- Run sections individually with psql (\i pg_health_checks.sql runs all of them);
-- none of these mutate data.

-- === 1. Autovacuum: is it running long, or falling behind? ===

-- Currently running autovacuum workers and how long they've been running.
-- A worker running longer than ~1 hour on a table you know isn't huge is a warning sign.
SELECT
    pid,
    now() - xact_start AS running_for,
    query
FROM pg_stat_activity
WHERE query ILIKE '%autovacuum%'
ORDER BY running_for DESC;

-- Dead tuple ratio per table. High dead_ratio with recent writes and no recent
-- autovacuum run means autovacuum is falling behind on that table.
SELECT
    schemaname,
    relname,
    n_live_tup,
    n_dead_tup,
    round(100.0 * n_dead_tup / GREATEST(n_live_tup + n_dead_tup, 1), 1) AS dead_pct,
    last_autovacuum,
    last_vacuum,
    autovacuum_count
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC
LIMIT 25;

-- How close is the database to transaction ID wraparound? age() growing without
-- bound (well past a few hundred million) means autovacuum isn't keeping up with
-- freezing and this needs attention before it becomes an outage.
SELECT
    datname,
    age(datfrozenxid) AS xid_age
FROM pg_database
ORDER BY xid_age DESC;

-- === 2. Table & index bloat (approximate, no extension required) ===

-- Rough bloat estimate per table: compares actual size to an estimate of the
-- "live data" size. Large gaps indicate the table would benefit from pg_repack
-- or better autovacuum tuning (more frequent vacuums before bloat accumulates).
SELECT
    schemaname,
    relname,
    pg_size_pretty(pg_table_size(relid)) AS table_size,
    n_live_tup,
    n_dead_tup,
    round(100.0 * n_dead_tup / GREATEST(n_live_tup + n_dead_tup, 1), 1) AS dead_pct
FROM pg_stat_user_tables
ORDER BY pg_table_size(relid) DESC
LIMIT 25;

-- Index sizes, to spot unusually large indexes worth REINDEX CONCURRENTLY-ing.
SELECT
    schemaname,
    relname AS table_name,
    indexrelname AS index_name,
    pg_size_pretty(pg_relation_size(indexrelid)) AS index_size,
    idx_scan AS scans
FROM pg_stat_user_indexes
ORDER BY pg_relation_size(indexrelid) DESC
LIMIT 25;

-- === 3. Locks: what's blocking what right now? ===

SELECT
    blocked.pid AS blocked_pid,
    blocked.query AS blocked_query,
    blocking.pid AS blocking_pid,
    blocking.query AS blocking_query,
    now() - blocked.query_start AS blocked_for
FROM pg_stat_activity AS blocked
JOIN pg_locks AS blocked_locks
    ON blocked_locks.pid = blocked.pid AND NOT blocked_locks.granted
JOIN pg_locks AS blocking_locks
    ON blocking_locks.locktype = blocked_locks.locktype
    AND blocking_locks.database IS NOT DISTINCT FROM blocked_locks.database
    AND blocking_locks.relation IS NOT DISTINCT FROM blocked_locks.relation
    AND blocking_locks.pid != blocked_locks.pid
    AND blocking_locks.granted
JOIN pg_stat_activity AS blocking
    ON blocking.pid = blocking_locks.pid
ORDER BY blocked_for DESC;

-- === 4. Connections: are we close to max_connections? ===

SELECT
    count(*) AS total_connections,
    count(*) FILTER (WHERE state = 'active') AS active,
    count(*) FILTER (WHERE state = 'idle') AS idle,
    count(*) FILTER (WHERE state = 'idle in transaction') AS idle_in_transaction,
    (SELECT setting::int FROM pg_settings WHERE name = 'max_connections') AS max_connections
FROM pg_stat_activity;

-- === 5. Sequential scans on your biggest tables ===

-- High seq_scan counts on tables well above ~20,000 rows suggest a missing index
-- (unless the planner has correctly decided a seq scan is cheaper for that query).
SELECT
    schemaname,
    relname,
    seq_scan,
    seq_tup_read,
    idx_scan,
    n_live_tup
FROM pg_stat_user_tables
WHERE n_live_tup > 20000
ORDER BY seq_scan DESC
LIMIT 25;
