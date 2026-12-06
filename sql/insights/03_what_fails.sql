--Insight 3 (what): which parts fail in each engine section, and how (FAA, 2000-2025).
--Top 5 named parts per section, with their share of the section and most common condition.
WITH parts AS (
  SELECT engine_section, part_name, count(*) AS reports,
         max_by(part_condition, cnt_cond) AS top_condition
  FROM (
    SELECT engine_section, part_name, part_condition,
           count(*) OVER (PARTITION BY engine_section, part_name, part_condition) AS cnt_cond
    FROM lakehouse.pm.sdr_reports
    WHERE engine_section IN ('fan', 'compressor', 'combustor', 'turbine', 'inlet')
      AND part_name IS NOT NULL AND part_name NOT IN ('UNKNOWN', 'UNK', 'NONE')
  )
  GROUP BY engine_section, part_name
),
ranked AS (
  SELECT *,
         round(100 * reports / sum(reports) OVER (PARTITION BY engine_section), 1) AS pct_of_section,
         row_number() OVER (PARTITION BY engine_section ORDER BY reports DESC, part_name) AS rank
  FROM parts
)
SELECT engine_section, rank, part_name, reports, pct_of_section, top_condition
FROM ranked
WHERE rank <= 5
ORDER BY engine_section, rank;