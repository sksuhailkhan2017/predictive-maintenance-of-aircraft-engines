// 1. What are the five most reported parts in each engine section?
MATCH (s:Section)-[r:HAS_PART]->(p:Part)
WITH s.name AS section, p.name AS part, r.reports AS reports
ORDER BY section, reports DESC, part
WITH section, collect({part: part, reports: reports})[..5] AS top_parts
UNWIND top_parts AS entry
RETURN section, entry.part AS part, entry.reports AS reports
ORDER BY section, reports DESC, part;

// 2. Which compressor part, condition and action combinations are most common?
MATCH (s:Section {name: 'compressor'})<-[:IN_SECTION]-(r:Report)
MATCH (r)-[:ABOUT_PART]->(p:Part)
MATCH (r)-[:PART_WAS]->(c:Condition)
MATCH (r)-[:LED_TO]->(a:Action)
RETURN p.name AS part, c.name AS condition,
        a.code AS action_code, a.description AS action,
        count(DISTINCT r) AS reports
ORDER BY reports DESC, part, condition, action_code;

// 3. Which engine models have the most turbine reports and what share involved shutdown?
MATCH (:Section {name:'turbine'})<-[:IN_SECTION]-(r:Report)
        -[:ON_ENGINE]->(e:EngineModel)
OPTIONAL MATCH (r)-[:LED_TO]->(a:Action {code: 'E'})
WITH e, count(DISTINCT r) AS turbine_reports,
    count(DISTINCT CASE WHEN a IS NOT NULL THEN r END) AS shutdown_reports
RETURN e.name AS engine_model, turbine_reports, shutdown_reports,
    round(100.0 * shutdown_reports / turbine_reports, 2) AS shutdown_pct
ORDER BY turbine_reports DESC, engine_model;

// 4. Which reported natures led to unscheduled landings in each section?
MATCH (s:Section)<-[:IN_SECTION]-(r:Report)-[:LED_TO]->(:Action{code: 'A'})
MATCH (r)-[:SHOWED]->(n:Nature)
RETURN s.name AS section, n.code AS nature_code, n.description AS nature,
    count(DISTINCT r) AS reports
ORDER BY section, reports DESC, nature_code;

// 5. Which sensors warn and which FAA parts are most reported, in each NASA section?
MATCH (s:Section)-[r:HAS_PART]->(p:Part)
WITH s, p.name AS part, r.reports AS reports
ORDER BY s.name, reports DESC, part
WITH s, collect({part: part, reports: reports})[..5] AS top_parts
MATCH (sensor:Sensor)-[w:WARNS]->(s)
UNWIND top_parts AS entry
RETURN s.name AS section, w.subset AS nasa_subset,
    sensor.name AS sensor, sensor.label AS sensor_label,
    w.median_lead_cycles AS median_lead_cycles,
    w.pct_engines_alarmed AS pct_engines_alarmed,
    entry.part AS faa_part, entry.reports AS faa_reports
ORDER BY section, nasa_subset, median_lead_cycles DESC, sensor,
    faa_reports DESC, faa_part;
