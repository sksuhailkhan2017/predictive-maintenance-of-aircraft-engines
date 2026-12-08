"""Index FAA reports from Iceberg."""
import json
import os
from datetime import date, datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

INDEX = "sdr_narratives"
ES_URL = os.getenv("ES_URL", "http://elasticsearch:9200")
MAPPING = Path(__file__).with_name("sdr_narratives_mapping.json")


def row_to_doc(row):
    values = row.asDict() if hasattr(row, "asDict") else dict(row)
    return {k: v.isoformat() if isinstance(v, (date, datetime)) else v
            for k, v in values.items() if v is not None}


def request(method, path, body=None, content_type="application/json"):
    if isinstance(body, dict):
        body = json.dumps(body).encode()
    elif isinstance(body, str):
        body = body.encode()
    req = Request(ES_URL + path, data=body, method=method,
                  headers={"Content-Type": content_type})
    try:
        with urlopen(req, timeout=120) as response:
            return json.load(response)
    except HTTPError as exc:
        print(exc.read().decode())
        raise


def send_batch(batch):
    result = request("POST", "/_bulk", "\n".join(batch) + "\n", "application/x-ndjson")
    if result.get("errors"):
        raise RuntimeError(next(x for x in result["items"] if x["index"].get("error")))


def main():
    from src.common.spark import get_spark
    spark = get_spark("index_sdr_reports")
    try:
        mapping = json.loads(MAPPING.read_text())
        df = spark.table("lakehouse.pm.sdr_reports").select(*mapping["mappings"]["properties"])
        try:
            request("DELETE", f"/{INDEX}")
        except HTTPError as exc:
            if exc.code != 404:
                raise
        request("PUT", f"/{INDEX}", mapping)
        batch, total = [], 0
        for row in df.toLocalIterator():
            doc = row_to_doc(row)
            batch.extend([json.dumps({"index": {"_index": INDEX, "_id": str(doc["report_id"])}}),
                          json.dumps(doc, allow_nan=False)])
            total += 1
            if len(batch) >= 4000:
                send_batch(batch)
                batch = []
                print(f"Processed {total}")
        if batch:
            send_batch(batch)
        request("POST", f"/{INDEX}/_refresh")
        count = request("GET", f"/{INDEX}/_count")["count"]
        print(f"Indexed documents: {count}")
        if count != total:
            raise RuntimeError(f"Expected {total}, got {count}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
