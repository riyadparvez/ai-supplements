---
name: postgresql-table-design
description: "Design or review PostgreSQL schemas: data types, constraints, indexing, JSONB, partitioning, and write/migration patterns. Use when creating or auditing PostgreSQL tables."
---

# PostgreSQL Table Design

## Core Principles

- **Primary keys**: Define a PK for entity tables (`BIGINT GENERATED ALWAYS AS IDENTITY`; use `UUID` with PG18+ `uuidv7()` or built-in `gen_random_uuid()` only when global/opaque IDs are needed). Time-series/event tables may use a natural composite key `(ts, device_id)` or omit a PK.
- **Normalize to 3NF first**: Denormalize only for measured read bottlenecks.
- **Constraints & defaults**: Add `NOT NULL` wherever semantically required; prefer explicit `DEFAULT`s.
- **Index real access paths**: PK/`UNIQUE` auto-create B-trees; **PostgreSQL does not auto-index FK columns**—add indexes on FK columns manually alongside frequent filters, sorts, and join keys.
- **Naming**: Use unquoted lowercase `snake_case` (unquoted identifiers fold to lowercase).

## Key Gotchas

- **Strict types**: Precision/length overflows error instead of truncating.
- **Sequence/identity gaps**: Rollbacks and concurrency leave gaps—normal; never try to make IDs gapless.
- **Heap storage**: Tables are not clustered by PK; `CLUSTER` is a one-off rewrite, not maintained on later writes.
- **MVCC**: Updates/deletes create dead tuples reclaimed by autovacuum; separate hot updated columns from wide cold columns.
- **`UNIQUE` + `NULL`**: Allows multiple `NULL`s by default; use `UNIQUE (...) NULLS NOT DISTINCT` (PG15+) unless duplicate `NULL`s are intended.
- **`CHECK` + `NULL`**: `NULL` passes `CHECK` constraints (three-valued logic)—pair with `NOT NULL`.

## Data Types

| Domain | Prefer | Avoid / Notes |
|---|---|---|
| Integers | `BIGINT` (`INTEGER` if constrained) | Avoid `SERIAL` (use `IDENTITY`) and `SMALLINT` unless space-critical |
| Money / exact | `NUMERIC(p, s)` | Never `money`, `REAL`, or `DOUBLE PRECISION` for currency |
| Floats | `DOUBLE PRECISION` | Over `REAL` unless storage-critical |
| Strings / binary | `TEXT`, `BYTEA` | Avoid `CHAR(n)`, `VARCHAR(n)`—use `TEXT` + `CHECK (length(col) <= n)` |
| Case-insensitive | Expression index `LOWER(col)` (ASCII) or non-deterministic collation (locale) | Use `citext` only if case-insensitive PK/FK/UNIQUE is required |
| Time | `TIMESTAMPTZ`, `DATE`, `INTERVAL` | Never `timestamp`, `timetz`, or `timestamptz(n)`; `now()` = tx start, `clock_timestamp()` = wall clock |
| Booleans | `BOOLEAN NOT NULL` | Unless tri-state is required |
| Enums | `TEXT` + `CHECK` or lookup table for evolving sets | `CREATE TYPE ... AS ENUM` only for small static sets |
| Arrays / Ranges | `T[]` (GIN for `@>`, `<@`, `&&`), `tstzrange`/`daterange` (GiST, `[)` bounds) | Don't use arrays for relational joins—use junction tables |
| Network / Geo / FTS | `INET`/`CIDR`/`MACADDR`, PostGIS (or 2D `POINT`/`POLYGON` + GiST), `TSVECTOR` + GIN | Always specify FTS config: `to_tsvector('english', col)` in both index and query |
| Semi-structured / Vec | `JSONB` (GIN), `vector` (`pgvector`) | Use `JSON` only if exact key order/whitespace must be preserved |
| Reusable / Structured | `CREATE DOMAIN`, `CREATE TYPE` (composite), `GENERATED ALWAYS AS (...) STORED` (`VIRTUAL` in PG18+) | Large values (>2 KB) auto-TOAST (`EXTENDED` default; tune `SET STORAGE` / `toast_tuple_target` if needed) |

## Table Types, RLS & Constraints

- **Table types**: Regular (durable), `TEMPORARY` (session-scoped, unlogged scratch), `UNLOGGED` (fast writes, not crash-safe—good for caches/staging).
- **RLS**: `ALTER TABLE tbl ENABLE ROW LEVEL SECURITY;` + `CREATE POLICY ... USING (...)` for row-level access control.
- **Constraints**:
  - **FK**: Set `ON DELETE`/`ON UPDATE` explicitly; index the referencing column; use `DEFERRABLE INITIALLY DEFERRED` for circular FKs.
  - **EXCLUDE**: Prevent overlaps with operators, e.g. `EXCLUDE USING gist (room_id WITH =, booking_period WITH &&)`.

## Indexing & JSONB

- **B-tree**: Equality, range, `ORDER BY`. Composite indexes require leftmost-prefix usage—put equality/most selective columns before range/sort columns.
- **Covering**: `CREATE INDEX ON tbl (id) INCLUDE (name, email)` for index-only scans.
- **Partial**: `CREATE INDEX ON tbl (user_id) WHERE status = 'active'` for hot subsets.
- **Expression**: `CREATE INDEX ON tbl (LOWER(email))`—query predicate must match expression identically.
- **GIN**: `JSONB`, arrays, full-text (`@@`), `pg_trgm` (`LIKE '%x%'`).
  - Default `GIN (jsonb_col)` accelerates `@>`, `?`, `?|`, `?&`.
  - `GIN (jsonb_col jsonb_path_ops)` is smaller/faster for `@>` containment only (no `?`/`?|`/`?&`).
  - For frequent scalar equality/range on JSONB keys, extract a `STORED` generated column and add a B-tree index; enforce shape with `CHECK (jsonb_typeof(col) = 'object')`.
- **GiST / BRIN**: GiST for ranges/geo/exclusion; BRIN for huge naturally ordered (append-only time-series) tables.

## Partitioning & Workload Patterns

- **Partitioning**: Use declarative `PARTITION BY RANGE | LIST | HASH` (never legacy inheritance) for >100M-row tables or fast retention drops (`DROP TABLE` partition). Partition key must be part of any `PRIMARY KEY`/`UNIQUE` constraint. (PostgreSQL 12+ supports FKs both to and from partitioned tables.) Consider TimescaleDB for time-series automation/compression.
- **Update-heavy tables**: Split hot/cold columns, set `fillfactor = 90`, avoid updating indexed columns to preserve HOT updates.
- **Insert-heavy workloads**: Minimize indexes, batch with `COPY`/multi-row `INSERT`, use `UNLOGGED` for rebuildable staging, defer index builds on bulk loads.
- **Upserts (`ON CONFLICT`)**: Requires a matching `UNIQUE` index (partial unique indexes work when `ON CONFLICT (...) WHERE <predicate>` matches the index predicate). Prefer `DO NOTHING` when no update is needed, and filter `DO UPDATE ... WHERE tbl.col IS DISTINCT FROM EXCLUDED.col` to skip no-op writes.
- **Safe evolution**: Most DDL is transactional (`BEGIN; ...; ROLLBACK;` to test), except `CREATE INDEX CONCURRENTLY`. Non-volatile `DEFAULT`s on `ADD COLUMN ... NOT NULL` are instant (PG11+); volatile defaults (`now()`, `gen_random_uuid()`) rewrite the table. `CREATE OR REPLACE FUNCTION` with a different signature creates an overload—`DROP` the old signature if unwanted.

## Notable Extensions

`pg_trgm` (fuzzy/`LIKE '%x%'`), `btree_gin`/`btree_gist` (mixed-type indexes), `postgis`, `pgvector`, `timescaledb`, `pgaudit`, `pgcrypto` (hashing; use built-in `gen_random_uuid()`/`uuidv7()` for UUIDs).

## Schema Example

```sql
CREATE TABLE users (
  user_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  email TEXT NOT NULL,
  name TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX users_email_lower_uidx ON users (LOWER(email));

CREATE TABLE orders (
  order_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(user_id),
  status TEXT NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'PAID', 'CANCELED')),
  total NUMERIC(10, 2) NOT NULL CHECK (total > 0),
  attrs JSONB NOT NULL DEFAULT '{}' CHECK (jsonb_typeof(attrs) = 'object'),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX orders_user_id_idx ON orders (user_id);
CREATE INDEX orders_attrs_gin_idx ON orders USING GIN (attrs);
```
