--Insight 5 (what): is the problem caught at inspection or only once it shows up in flight?
--pct_in_flight_known leaves out reports with no stage of operation.
SELECT engine_section,
       count(*) AS reports,
       round(100 * avg(CASE WHEN found_phase = 'inspection' THEN 1 ELSE 0 END), 1) AS pct_inspection,
       round(100 * avg(CASE WHEN found_phase = 'in_flight' THEN 1 ELSE 0 END), 1) AS pct_in_flight,
       round(100 * avg(CASE WHEN found_phase = 'ground' THEN 1 ELSE 0 END), 1) AS pct_ground,
       round(100 * avg(CASE WHEN found_phase = 'unknown' THEN 1 ELSE 0 END), 1) AS pct_unknown,
       round(100 * sum(CASE WHEN found_phase = 'in_flight' THEN 1 ELSE 0 END)
             / sum(CASE WHEN found_phase <> 'unknown' THEN 1 ELSE 0 END), 1) AS pct_in_flight_known
FROM lakehouse.pm.sdr_reports
GROUP BY engine_section
ORDER BY pct_in_flight_known DESC;