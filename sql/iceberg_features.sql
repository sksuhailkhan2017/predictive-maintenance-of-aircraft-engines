--Iceberg features: snapshots, time travel, schema evolution.

DROP TABLE IF EXISTS lakehouse.pm.iceberg_demo PURGE;

-- 1. create the table from the train rows (snapshot 1)
CREATE TABLE lakehouse.pm.iceberg_demo
USING iceberg
PARTITIONED BY (split)
AS SELECT subset, split, unit, cycle, sensor_11, rul
   FROM lakehouse.pm.engine_cycles
   WHERE subset = 'FD001' AND split = 'train';

-- name this snapshot so we can come back to it
ALTER TABLE lakehouse.pm.iceberg_demo CREATE TAG train_only;

-- 2. append the test rows (snapshot 2)
INSERT INTO lakehouse.pm.iceberg_demo
SELECT subset, split, unit, cycle, sensor_11, rul
FROM lakehouse.pm.engine_cycles
WHERE subset = 'FD001' AND split = 'test';

SELECT split, count(*) FROM lakehouse.pm.iceberg_demo GROUP BY split ORDER BY split;
-- test   13096
-- train  20631

-- 3. every commit is a snapshot
SELECT snapshot_id, parent_id, operation, summary['added-records'] AS added_records
FROM lakehouse.pm.iceberg_demo.snapshots
ORDER BY committed_at;
-- <id 1>  NULL     append  20631
-- <id 2>  <id 1>   append  13096

SELECT name, type FROM lakehouse.pm.iceberg_demo.refs ORDER BY name;
-- main        BRANCH
-- train_only  TAG

-- 4. time travel: read the table as it was before the insert
SELECT count(*) FROM lakehouse.pm.iceberg_demo VERSION AS OF 'train_only';
-- 20631

SELECT count(*) FROM lakehouse.pm.iceberg_demo;
-- 33727

-- the same works with a snapshot id or a time, e.g.
--   SELECT count(*) FROM lakehouse.pm.iceberg_demo VERSION AS OF <id 1>;
--   SELECT count(*) FROM lakehouse.pm.iceberg_demo TIMESTAMP AS OF '<committed_at of snapshot 1>';

-- 5. schema evolution: add a column without rewriting the old data files
ALTER TABLE lakehouse.pm.iceberg_demo ADD COLUMN health_state string;

UPDATE lakehouse.pm.iceberg_demo
SET health_state = CASE WHEN rul <= 30 THEN 'near_failure' ELSE 'healthy' END
WHERE split = 'train';

SELECT split, health_state, count(*) FROM lakehouse.pm.iceberg_demo
GROUP BY split, health_state ORDER BY split, health_state;
-- test   NULL          13096
-- train  healthy       17531
-- train  near_failure  3100

-- the old snapshot still reads with its old schema (no health_state column)
SELECT * FROM lakehouse.pm.iceberg_demo VERSION AS OF 'train_only' LIMIT 1;
-- one row with 6 columns: subset, split, unit, cycle, sensor_11, rul

SELECT snapshot_id, operation FROM lakehouse.pm.iceberg_demo.snapshots ORDER BY committed_at;
-- <id 1>  append
-- <id 2>  append
-- <id 3>  overwrite