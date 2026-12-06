# ADR-001: Iceberg Hadoop catalog on HDFS

Status: accepted

## Context

Both tables (`engine_cycles` and `sdr_reports`) are Iceberg tables. Iceberg needs a
catalog that tracks where the current metadata file of each table is. The project runs
on one laptop in Docker with HDFS and Spark standalone.

## Decision

Use the Iceberg Hadoop catalog, configured in `docker/spark-defaults.conf`:

- catalog name `lakehouse`, type `hadoop`
- warehouse `hdfs://namenode:8020/warehouse`
- tables live in namespace `pm`, e.g. `lakehouse.pm.engine_cycles`

Each table is a folder in HDFS (`/warehouse/pm/<table>`) with `data/` (Parquet files)
and `metadata/` (snapshots, manifests and a version hint).

## Why

- No extra service: no Hive metastore, Nessie or REST server to run and keep alive.
- Everything is files in HDFS, so it fits the course stack and is easy to inspect.
- Snapshots, time travel and schema evolution still work (see `sql/iceberg_features.sql`).

## Consequences

- Fine for one writer at a time, which is our case. The Hadoop catalog relies on file
  renames for commits and is not safe for many concurrent writers.
- Only Spark jobs configured with this catalog can find the tables.
- In production we would use a REST, Nessie or Glue catalog instead.