#Runs every query in sql/insights in order.
#Each result is saved as an Iceberg table (lakehouse.pm.insight) so later
#queries can read it, and as a TSV in reports/insights for the report and slides.

import sys
from pathlib import Path

from src.common.spark import get_spark

ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "sql" / "insights"
OUT_DIR = ROOT / "reports" / "insights"

def run(spark, path):
    query = path.read_text().strip().rstrip(";")
    table = f"lakehouse.pm.insight_{path.stem}"
    df = spark.sql(query)
    df.writeTo(table).createOrReplace()
    result = spark.table(table).toPandas()
    result.to_csv(OUT_DIR / f"{path.stem}.tsv", sep="\t", index=False)
    print(f"\n== {path.stem} ({len(result)} rows) -> {table}")
    print(result.to_string(index=False))

def main():
    only = sys.argv[1:]  # optional: run only files whose name starts with these, e.g. 03
    spark = get_spark("run_insights")
    spark.sql("CREATE NAMESPACE IF NOT EXISTS lakehouse.pm")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(SQL_DIR.glob("*.sql")):
        if not only or any(path.stem.startswith(o) for o in only):
            run(spark, path)
    spark.stop()

if __name__ == "__main__":
    main()