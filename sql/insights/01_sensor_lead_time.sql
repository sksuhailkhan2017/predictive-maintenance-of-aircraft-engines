-- Insight 1 (when): how many cycles before failure does each sensor show wear?
-- FD001 and FD003 (one operating condition), train engines (run to failure).
-- Method, per engine and sensor:
-- baseline = mean and std of the first 30 cycles (engine assumed healthy)
-- smooth   = 10-cycle rolling mean
-- alarm    = first cycle after 30 where |smooth - baseline| > 3 * baseline std
-- lead     = max_cycle - alarm cycle (cycles of warning before failure)
WITH names AS (
  SELECT * FROM VALUES
    ('sensor_2', 'T24 LPC outlet temp'), ('sensor_3', 'T30 HPC outlet temp'),
    ('sensor_4', 'T50 LPT outlet temp'), ('sensor_7', 'P30 HPC outlet pressure'),
    ('sensor_8', 'Nf fan speed'), ('sensor_9', 'Nc core speed'),
    ('sensor_11', 'Ps30 HPC static pressure'), ('sensor_12', 'phi fuel flow / Ps30'),
    ('sensor_13', 'NRf corrected fan speed'), ('sensor_14', 'NRc corrected core speed'),
    ('sensor_15', 'BPR bypass ratio'), ('sensor_17', 'htBleed bleed enthalpy'),
    ('sensor_20', 'W31 HPT coolant bleed'), ('sensor_21', 'W32 LPT coolant bleed')
    AS t(sensor, sensor_name)
),
long AS (
  SELECT subset, unit, cycle, max_cycle, sensor, value
  FROM lakehouse.pm.engine_cycles
  LATERAL VIEW stack(14,
    'sensor_2', sensor_2, 'sensor_3', sensor_3, 'sensor_4', sensor_4, 'sensor_7', sensor_7,
    'sensor_8', sensor_8, 'sensor_9', sensor_9, 'sensor_11', sensor_11, 'sensor_12', sensor_12,
    'sensor_13', sensor_13, 'sensor_14', sensor_14, 'sensor_15', sensor_15, 'sensor_17', sensor_17,
    'sensor_20', sensor_20, 'sensor_21', sensor_21) AS sensor, value
  WHERE subset IN ('FD001', 'FD003') AND split = 'train'
),
baseline AS (
  SELECT subset, unit, sensor, avg(value) AS base_mean, stddev(value) AS base_std
  FROM long WHERE cycle <= 30
  GROUP BY subset, unit, sensor
),
smoothed AS (
  SELECT l.subset, l.unit, l.cycle, l.max_cycle, l.sensor,
         avg(l.value) OVER (PARTITION BY l.subset, l.unit, l.sensor ORDER BY l.cycle
                            ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS smooth,
         b.base_mean, b.base_std
  FROM long l JOIN baseline b USING (subset, unit, sensor)
),
alarms AS (
  SELECT subset, unit, sensor, max(max_cycle) AS max_cycle,
         min(CASE WHEN cycle > 30 AND abs(smooth - base_mean) > 3 * base_std THEN cycle END) AS alarm_cycle
  FROM smoothed
  GROUP BY subset, unit, sensor
)
SELECT subset, sensor, first(sensor_name) AS sensor_name,
       count(*) AS engines,
       round(100 * avg(CASE WHEN alarm_cycle IS NOT NULL THEN 1 ELSE 0 END), 1) AS pct_engines_alarmed,
       percentile_approx(max_cycle - alarm_cycle, 0.5) AS median_lead_cycles,
       percentile_approx(max_cycle - alarm_cycle, 0.1) AS p10_lead_cycles
FROM alarms JOIN names USING (sensor)
GROUP BY subset, sensor
ORDER BY subset, median_lead_cycles DESC;