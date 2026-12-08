"""Run example searches and save actual responses."""
import json
from pathlib import Path
from src.search.index_sdr import INDEX, request


def main():
    root = Path(__file__).resolve().parents[2]
    output = root / "reports/search"
    output.mkdir(parents=True, exist_ok=True)
    for path in sorted(Path(__file__).with_name("queries").glob("*.json")):
        body = json.loads(path.read_text())
        body["track_total_hits"] = True
        result = request("POST", f"/{INDEX}/_search", body)
        (output / path.name).write_text(json.dumps(result, indent=2) + "\n")
        print(path.stem, result["hits"]["total"]["value"])
    mapping = json.loads(Path(__file__).with_name("sdr_narratives_mapping.json").read_text())
    checks = {}
    for rule in mapping["settings"]["analysis"]["filter"]["aviation_synonyms"]["synonyms"]:
        checks[rule] = {term: request("POST", f"/{INDEX}/_count", {"query": {"multi_match": {"query": term, "fields": ["part_name", "narrative"], "type": "phrase", "analyzer": "aviation_index"}}})["count"] for term in rule.split(", ")}
    checks["exact_phrase_baseline"] = request("POST", f"/{INDEX}/_count", {"query": {"match_phrase": {"narrative": {"query": "high pressure turbine", "analyzer": "aviation_index"}}}})["count"]
    checks["document_count"] = request("GET", f"/{INDEX}/_count")["count"]
    checks["analyze"] = request("POST", f"/{INDEX}/_analyze", {"analyzer": "aviation_search", "text": "HPT blade"})
    (output / "verification.json").write_text(json.dumps(checks, indent=2) + "\n")


if __name__ == "__main__":
    main()
