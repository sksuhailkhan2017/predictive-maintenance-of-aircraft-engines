"""Index lakehouse.pm.sdr_reports into Elasticsearch (index sdr_narratives).

Run inside pm-spark-master:
  spark-submit /opt/project/src/search/index_sdr.py
"""
import json
from datetime import date
from itertools import islice
from pathlib import Path

from src.search.es import INDEX, request

MAPPING = Path(__file__).with_name("sdr_narratives_mapping.json")
BATCH = 2000
FIELDS = ["report_id", "difficulty_date", "report_year", "jasc_code", "engine_section",
          "aircraft_make", "aircraft_model", "engine_make", "engine_model",
          "part_name", "part_condition", "part_location", "part_total_time",
          "found_phase", "stage_code", "nature_of_condition", "precaution_code", "narrative"]


def row_to_doc(row):
    """One table row (dict) to one Elasticsearch document: ISO dates, no empty fields."""
    doc = {}
    for field in FIELDS:
        value = row.get(field)
        if isinstance(value, str):
            value = value.strip()
        if value is None or value == "":
            continue
        if isinstance(value, date):
            value = value.isoformat()
        doc[field] = value
    return doc


def bulk_body(docs):
    """Turn documents into the newline-delimited body that _bulk expects."""
    lines = []
    for doc in docs:
        lines.append(json.dumps({"index": {"_index": INDEX, "_id": doc["report_id"]}}))
        lines.append(json.dumps(doc))
    return "\n".join(lines) + "\n"


def recreate_index():
    exists = True
    try:
        request("HEAD", f"/{INDEX}")
    except RuntimeError:
        exists = False
    if exists:
        request("DELETE", f"/{INDEX}")
    request("PUT", f"/{INDEX}", json.loads(MAPPING.read_text(encoding="utf-8")))


def main():
    from src.common.spark import get_spark

    spark = get_spark("index_sdr")
    spark.sparkContext.setLogLevel("WARN")
    try:
        recreate_index()
        rows = spark.table("lakehouse.pm.sdr_reports").select(*FIELDS).toLocalIterator()
        docs = (row_to_doc(r.asDict()) for r in rows)
        sent = 0
        while batch := list(islice(docs, BATCH)):
            result = request("POST", "/_bulk", bulk_body(batch), ndjson=True)
            if result.get("errors"):
                failed = next(i for i in result["items"] if i["index"].get("error"))
                raise RuntimeError(f"bulk error: {failed}")
            sent += len(batch)
        request("POST", f"/{INDEX}/_refresh")
        count = request("GET", f"/{INDEX}/_count")["count"]
        print(f"sent {sent:,} documents, {INDEX} now holds {count:,}", flush=True)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
