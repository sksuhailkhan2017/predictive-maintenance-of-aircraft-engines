"""Small evaluation of the Graph RAG answers.

For five fixed questions it checks, without a human grader:
- citations: every [report_id] in the answer is one of the retrieved reports (no made-up ids)
- coverage: the answer mentions the facts we expect for that question
Results go to reports/rag/evaluation.tsv and the full answers to reports/rag/answers.md.

Run inside pm-spark-master:  python3 /opt/project/src/rag/evaluate.py
"""
import csv
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.rag.graph_rag import MODEL_NAME, NEO4J_URI, answer  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "reports" / "rag"

# question, words the answer should contain (any spelling in each group counts)
QUESTIONS = [
    ("What usually goes wrong with the compressor in real fleets, and what do crews do about it?",
     [["stall"], ["landing", "shutdown"]]),
    ("How early do sensors warn before a compressor failure, and which sensor is most reliable?",
     [["sensor_11", "ps30"], ["cycle"]]),
    ("Which turbine parts fail most often and how are turbine problems usually found?",
     [["blade"], ["inspection", "in_flight", "in flight"]]),
    ("What happens when a fan blade is damaged?",
     [["blade"], ["vibration", "fod", "foreign object", "damaged"]]),
    ("The simulation shows compressor wear building up before failure. Which real compressor "
     "failures could condition monitoring catch earlier?",
     [["stall"], ["cycle", "sensor"]]),
]


def cited_ids(text):
    """Ids inside [...]; one bracket can hold several, e.g. [A1, B2]."""
    ids = set()
    for group in re.findall(r"\[([^\[\]]+?)\]", text or ""):
        ids.update(part.strip() for part in re.split(r"[,;]", group) if part.strip())
    return ids - {"graph"}


def score(result, expected):
    text = (result["answer"] or "").lower()
    retrieved = {d["report_id"] for d in result["reports"]}
    cited = cited_ids(result["answer"])
    return {
        "answered": result["answer"] is not None,
        "cited_reports": len(cited & retrieved),
        "invented_ids": len(cited - retrieved),
        "facts_covered": sum(any(w in text for w in group) for group in expected),
        "facts_expected": len(expected),
    }


def main():
    from neo4j import GraphDatabase

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows, answers = [], [f"# Graph RAG answers ({MODEL_NAME})", ""]
    with GraphDatabase.driver(NEO4J_URI, auth=("neo4j", os.environ["NEO4J_PASSWORD"])) as driver:
        with driver.session(database="neo4j") as session:
            for n, (question, expected) in enumerate(QUESTIONS, start=1):
                result = answer(question, session)
                s = score(result, expected)
                rows.append({"q": n, "question": question, "sections": ",".join(result["sections"]), **s})
                answers += [f"## {n}. {question}", "", result["answer"] or "(no LLM answer)", ""]
                print(f"Q{n}: answered={s['answered']} cited={s['cited_reports']} "
                      f"invented={s['invented_ids']} facts={s['facts_covered']}/{s['facts_expected']}", flush=True)
    with (OUT_DIR / "evaluation.tsv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    (OUT_DIR / "answers.md").write_text("\n".join(answers) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
