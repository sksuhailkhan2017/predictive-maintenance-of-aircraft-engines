--Insight 2 (when): under six operating conditions (FD002, FD004) the raw sensors jump with
--the flight condition and hide the wear. Normalising each sensor per regime brings the signal back.
--Same alarm rule as insight 1, run twice:
--raw = sensor value as recorded
--normalised = (value - regime mean) / regime std, regime stats from all engines' first 30 cycles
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
  SELECT subset, unit, cycle, max_cycle, regime, sensor, value
  FROM lakehouse.pm.engine_cycles
  LATERAL VIEW stack(14,
    'sensor_2', sensor_2, 'sensor_3', sensor_3, 'sensor_4', sensor_4, 'sensor_7', sensor_7,
    'sensor_8', sensor_8, 'sensor_9', sensor_9, 'sensor_11', sensor_11, 'sensor_12', sensor_12,
    'sensor_13', sensor_13, 'sensor_14', sensor_14, 'sensor_15', sensor_15, 'sensor_17', sensor_17,
    'sensor_20', sensor_20, 'sensor_21', sensor_21) AS sensor, value
  WHERE subset IN ('FD002', 'FD004') AND split = 'train'
),
regime_stats AS (
  SELECT subset, regime, sensor, avg(value) AS r_mean, stddev(value) AS r_std
  FROM long WHERE cycle <= 30
  GROUP BY subset, regime, sensor
),
both_methods AS (
  SELECT l.subset, l.unit, l.cycle, l.max_cycle, l.sensor, m.method,
         CASE WHEN m.method = 'raw' THEN l.value
              ELSE (l.value - r.r_mean) / nullif(r.r_std, 0) END AS v
  FROM long l
  JOIN regime_stats r USING (subset, regime, sensor)
  CROSS JOIN (SELECT explode(array('raw', 'normalised')) AS method) m
),
baseline AS (
  SELECT subset, unit, sensor, method, avg(v) AS base_mean, stddev(v) AS base_std
  FROM both_methods WHERE cycle <= 30
  GROUP BY subset, unit, sensor, method
),
smoothed AS (
  SELECT x.subset, x.unit, x.cycle, x.max_cycle, x.sensor, x.method,
         avg(x.v) OVER (PARTITION BY x.subset, x.unit, x.sensor, x.method ORDER BY x.cycle
                        ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) AS smooth,
         b.base_mean, b.base_std
  FROM both_methods x JOIN baseline b USING (subset, unit, sensor, method)
),
alarms AS (
  SELECT subset, unit, sensor, method, max(max_cycle) AS max_cycle,
         min(CASE WHEN cycle > 30 AND abs(smooth - base_mean) > 3 * base_std THEN cycle END) AS alarm_cycle
  FROM smoothed
  GROUP BY subset, unit, sensor, method
)
SELECT subset, sensor, first(sensor_name) AS sensor_name, method,
       count(*) AS engines,
       round(100 * avg(CASE WHEN alarm_cycle IS NOT NULL THEN 1 ELSE 0 END), 1) AS pct_engines_alarmed,
       percentile_approx(max_cycle - alarm_cycle, 0.5) AS median_lead_cycles
FROM alarms JOIN names USING (sensor)
GROUP BY subset, sensor, method
ORDER BY subset, sensor, method DESC;