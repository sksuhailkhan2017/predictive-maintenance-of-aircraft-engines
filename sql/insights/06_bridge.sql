--Insight 6 (bridge): join the "when" and "what" answers on engine_section.
--NASA side: warning time of sensor_11 (Ps30), the one sensor that alarms on every engine in
--all four subsets (normalised per regime for FD002/FD004), from insights 1 and 2.
--FAA side: how often that section fails in real fleets and how it is found, from insights 4 and 5.
--compressor_or_fan (FD003/FD004) is matched to both compressor and fan.
WITH nasa AS (
  SELECT subset, median_lead_cycles FROM lakehouse.pm.insight_01_sensor_lead_time
  WHERE sensor = 'sensor_11'
  UNION ALL
  SELECT subset, median_lead_cycles FROM lakehouse.pm.insight_02_regime_normalisation
  WHERE sensor = 'sensor_11' AND method = 'normalised'
),
nasa_section AS (
  SELECT faa_section,
         concat_ws(', ', sort_array(collect_list(subset))) AS nasa_subsets,
         min(median_lead_cycles) AS min_lead_cycles,
         max(median_lead_cycles) AS max_lead_cycles
  FROM nasa
  LATERAL VIEW explode(CASE WHEN subset IN ('FD001', 'FD002') THEN array('compressor')
                            ELSE array('compressor', 'fan') END) s AS faa_section
  GROUP BY faa_section
)
SELECT n.faa_section AS engine_section, n.nasa_subsets,
       n.min_lead_cycles, n.max_lead_cycles,
       f.reports AS faa_reports, a.median_part_hours,
       f.pct_inspection, f.pct_in_flight, f.pct_in_flight_known
FROM nasa_section n
JOIN lakehouse.pm.insight_05_how_found f ON f.engine_section = n.faa_section
JOIN lakehouse.pm.insight_04_service_age a ON a.engine_section = n.faa_section
ORDER BY engine_section;