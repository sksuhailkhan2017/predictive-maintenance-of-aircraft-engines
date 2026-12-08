import os
from itertools import islice
from pathlib import Path

UNKNOWN_PARTS = {"UNKNOWN", "UNK", "NONE"}

def clean_text(value):
    if value is None:
        return None
    return str(value).strip() or None

def row_to_params(row):
    part = clean_text(row["part_name"])
    if part and part.upper() in UNKNOWN_PARTS:
        part = None

    make = clean_text(row["engine_make"])
    model = clean_text(row["engine_model"])
    engine_name = f"{make or ''} {model}".strip() if model else None

    return {
        "id" : row["report_id"],
        "year" : row["report_year"],
        "found_phase" : row["found_phase"],
        "stage_code" : row["stage_code"],
        "part_hours" : row["part_total_time"],
        "section" : row["engine_section"],
        "part" : part,
        "condition" : clean_text(row["part_condition"]),
        "nature_code" : clean_text(row["nature_of_condition"]),
        "action_code" : clean_text(row["precaution_code"]),
        "engine_name" : engine_name,
        "engine_make" : make,                            
    }

SECTIONS = ("fan", "compressor", "combustor", "turbine", "inlet", "other_engine")

ACTIONS = {
    "A" : "Unscheduled landing",
    "B" : "Emergency descent",
    "C" : "Aborted takeoff",
    "D" : "Return to block",
    "E" : "Engine shutdown",
    "F" : "Activate fire extinguisher",
    "G" : "Oxygen mask deployed",
    "H" : "Deactivate systems or circuits",
    "I" : "Cabin depressurization",
    "J" : "Dump fuel",
    "K" : "None",
    "L" : "Aborted approach",
    "O" : "Other",
    "R" : "Autorotation",
    "0" : "Not available",
}

NATURES = {
    "A" : "Flame or fire",
    "B" : "Smoke, fumes, odors, or sparks",
    "C" : "Foreign object damage",
    "D" : "In-flight separation",
    "E" : "Vibration or buffet",
    "F" : "Flight controls affected",
    "G" : "Multiple failure",
    "H" : "Electrical power loss, 50 percent",
    "I" : "Flight attitude instruments",
    "J" : "Warning indication",
    "K" : "Fluid loss",
    "L" : "No test",
    "M" : "Over temperature",
    "N" : "False warning",
    "O" : "Other",
    "P" : "No warning indication",
    "R" : "Partial RPM or power loss",
    "S" : "Systems affected",
    "T" : "Engine case penetration",
    "W" : "Inadequate quality control",
    "X" : "Engine flameout",
    "Y" : "Engine stoppage",
    "Z" : "Significant failure report",
    "0" : "Not available",
}

LOAD_REPORTS = """
UNWIND $rows AS row
MERGE (report:Report {id: row.id})
SET report.year = row.year,
    report.found_phase = row.found_phase,
    report.stage_code = row.stage_code,
    report.part_hours = row.part_hours

MERGE (section:Section {name: row.section})
MERGE (report)-[:IN_SECTION]->(section)

FOREACH (_ IN CASE WHEN row.part IS NULL THEN [] ELSE [1] END |
    MERGE (part:Part {name: row.part})
    MERGE (report)-[:ABOUT_PART]->(part)
)
FOREACH (_ IN CASE WHEN row.condition IS NULL THEN [] ELSE [1] END |
    MERGE (condition:Condition {name: row.condition})
    MERGE (report)-[:PART_WAS]->(condition)
)
FOREACH (_ IN CASE WHEN row.nature_code IS NULL THEN [] ELSE [1] END |
    MERGE (nature:Nature {code: row.nature_code})
    MERGE (report)-[:SHOWED]->(nature)
)
FOREACH (_ IN CASE WHEN row.action_code IS NULL THEN [] ELSE [1] END |
    MERGE (action:Action {code: row.action_code})
    MERGE (report)-[:LED_TO]->(action)
)
FOREACH (_ IN CASE WHEN row.engine_name IS NULL THEN [] ELSE [1] END |
    MERGE (engine:EngineModel {name: row.engine_name})
    SET engine.make = row.engine_make
    MERGE (report)-[:ON_ENGINE]->(engine)
)
"""

COUNT_SECTION_PARTS = """
MATCH  (section:Section)<-[:IN_SECTION]-(report:Report)-[:ABOUT_PART]->(part:Part)
WITH section, part, count(DISTINCT report) AS reports
MERGE (section)-[link:HAS_PART]->(part)
SET link.reports = reports
"""

def apply_schema(session):
    schema = Path(__file__).with_name("schema.cypher").read_text(encoding="utf-8")
    for statement in schema.split(";"):
        if statement.strip():
            session.run(statement.strip()).consume()

def load_faa(session, spark):
    session.run(
        "UNWIND $sections AS name MERGE (:Section {name: name})",
        sections=list(SECTIONS),
    ).consume()

    session.run(
        """
        UNWIND keys($descriptions) AS code
        MERGE (action:Action {code: code})
        SET action.description = $descriptions[code]
        """,
        descriptions=ACTIONS,
    ).consume()

    session.run(
        """
        UNWIND keys($descriptions) AS code
        MERGE (nature:Nature {code: code})
        SET nature.description = $descriptions[code]
        """,
        descriptions=NATURES,
    ).consume()

    reports = spark.table("lakehouse.pm.sdr_reports").select(
        "report_id", "report_year", "found_phase", "stage_code", "part_total_time",
        "engine_section", "part_name", "part_condition", "nature_of_condition",
        "precaution_code", "engine_make", "engine_model",
    )

    rows = (row_to_params(row) for row in reports.toLocalIterator())
    while batch := list(islice(rows, 5000)):
        session.run(LOAD_REPORTS, rows=batch).consume()

    session.run(COUNT_SECTION_PARTS).consume()

    total= session.run("MATCH (r:Report) RETURN count(r) As total").single()
    print(f"Neo4j Report nodes: {total['total']:,}", flush=True)

    for record in session.run(
        """
        MATCH (s:Section)<-[:IN_SECTION]-(r:Report)
        RETURN s.name AS section, count(r) AS reports
        ORDER BY section
        """
    ):
        print(f"{record['section']}: {record['reports']:,}", flush=True)

def load_nasa(session, spark):
    subset_sections = {
        "FD001" : ["compressor"],
        "FD002" : ["compressor"],
        "FD003" : ["compressor", "fan"],
        "FD004" : ["compressor", "fan"],
    }

    session.run(
        """
        UNWIND keys($subset_sections) AS name
        MERGE (subset:NasaSubset {name: name})
        SET subset.fault_modes = $subset_sections[name]
        with subset
        UNWIND subset.fault_modes AS section_name
        MATCH (section:Section {name: section_name})
        MERGE (subset)-[:DEGRADES]->(section)
        """,
        subset_sections=subset_sections,
    ).consume()

    columns = (
        "subset", "sensor", "sensor_name",
        "median_lead_cycles", "pct_engines_alarmed",
    )

    lead_times = spark.table("lakehouse.pm.insight_01_sensor_lead_time").where(
        "subset IN ('FD001', 'FD003')"
    ).select(*columns)

    normalised = spark.table("lakehouse.pm.insight_02_regime_normalisation").where(
        "subset IN ('FD002', 'FD004') AND method = 'normalised'"
    ).select(*columns)

    rows = [
        row.asDict() 
        for row in lead_times.unionByName(normalised).toLocalIterator()
    ]

    session.run(
        """
        UNWIND $rows AS row
        MATCH (:NasaSubset {name: row.subset})-[:DEGRADES]->(section:Section)
        MERGE (sensor:Sensor {name: row.sensor})
        SET sensor.label = row.sensor_name
        MERGE (sensor)-[warning:WARNS {subset: row.subset}]->(section)
        SET warning.median_lead_cycles = row.median_lead_cycles,
            warning.pct_engines_alarmed = row.pct_engines_alarmed
        """,
        rows=rows,
    ).consume()

def main():
    from neo4j import GraphDatabase
    from src.common.spark import get_spark

    password = os.environ["NEO4J_PASSWORD"]
    spark = get_spark("load_graph")
    try:
        spark.sparkContext.setLogLevel("WARN")
        with GraphDatabase.driver(
            "bolt://neo4j:7687", auth=("neo4j", password)    
        ) as driver:
            with driver.session(database="neo4j") as session:
                apply_schema(session)
                load_faa(session, spark)
                load_nasa(session, spark)
    finally:
        spark.stop()

if __name__ == "__main__":
    main()
