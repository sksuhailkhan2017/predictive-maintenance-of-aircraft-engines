"""Run the example searches in src/search/queries and save the results.

Each query file holds {"question": ..., "body": ...}. The result summary
(total hits, top hits, aggregations) goes to reports/search/<name>.json.

Run inside pm-spark-master (no Spark needed):
  python3 /opt/project/src/search/run_searches.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.search.es import search  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
QUERY_DIR = Path(__file__).with_name("queries")
OUT_DIR = ROOT / "reports" / "search"
SHOW = ["report_id", "report_year", "engine_section", "part_name", "part_condition", "found_phase"]


def summarise(question, result):
    hits = result["hits"]
    top = []
    for hit in hits["hits"][:5]:
        src = hit["_source"]
        row = {k: src.get(k) for k in SHOW}
        row["narrative"] = (src.get("narrative") or "")[:160]
        top.append(row)
    return {"question": question, "total_hits": hits["total"]["value"],
            "top_hits": top, "aggregations": result.get("aggregations", {})}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(QUERY_DIR.glob("*.json")):
        spec = json.loads(path.read_text(encoding="utf-8"))
        summary = summarise(spec["question"], search(spec["body"]))
        (OUT_DIR / path.name).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(f"\n== {path.stem}: {summary['total_hits']:,} hits")
        print(f"   {spec['question']}")
        for row in summary["top_hits"][:3]:
            print(f"   - {row['part_name']} | {row['part_condition']} | {row['narrative'][:90]}")
        for name, agg in summary["aggregations"].items():
            # significant_text sits one level down, inside the sampler
            buckets = agg.get("buckets") or agg.get("words", {}).get("buckets", [])
            shown = ", ".join(f"{b.get('key_as_string', b['key'])}: {b['doc_count']}" for b in buckets[:8])
            print(f"   {name}: {shown}")


if __name__ == "__main__":
    main()
