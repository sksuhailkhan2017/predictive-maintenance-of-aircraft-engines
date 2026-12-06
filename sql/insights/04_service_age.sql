--Insight 4 (what): at what service age do parts fail? Hours on the part when the report was filed.
--part_total_time is only filled in about a quarter of reports, and a few values are typos
--(over 150,000 hours, more than any airframe flies), so those are left out.
SELECT engine_section,
       count(*) AS reports,
       count(part_hours) AS reports_with_hours,
       percentile_approx(part_hours, 0.25) AS p25_part_hours,
       percentile_approx(part_hours, 0.5) AS median_part_hours,
       percentile_approx(part_hours, 0.75) AS p75_part_hours,
       percentile_approx(aircraft_total_time, 0.5) AS median_aircraft_hours
FROM (
  SELECT engine_section, aircraft_total_time,
         CASE WHEN part_total_time BETWEEN 1 AND 150000 THEN part_total_time END AS part_hours
  FROM lakehouse.pm.sdr_reports
)
GROUP BY engine_section
ORDER BY median_part_hours;