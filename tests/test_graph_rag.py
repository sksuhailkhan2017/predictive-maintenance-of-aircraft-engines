from src.rag.evaluate import cited_ids, score
from src.rag.graph_rag import build_prompt, find_sections


def test_find_sections_from_words_and_abbreviations():
    assert find_sections("Why do HPT blades crack?") == ["turbine"]
    assert find_sections("compressor stall on takeoff") == ["compressor"]
    assert find_sections("What fails most?") == ["fan", "compressor", "combustor", "turbine"]


def test_prompt_contains_evidence_and_question():
    facts = {"compressor": {"top_parts": [{"part": "COMPRESSOR", "reports": 859}],
                            "chains": [{"part": "COMPRESSOR", "condition": "STALLED",
                                        "action": "Unscheduled landing", "reports": 197}],
                            "found_phase": [{"phase": "in_flight", "reports": 1561}],
                            "warning_sensors": []}}
    docs = [{"report_id": "R1", "engine_section": "compressor", "narrative": "NR 2 ENG STALL"}]
    prompt = build_prompt("What goes wrong?", facts, docs)
    assert "COMPRESSOR -> STALLED -> Unscheduled landing (197)" in prompt
    assert "[R1]" in prompt
    assert prompt.rstrip().endswith("ANSWER:")


def test_score_flags_invented_citations():
    result = {"answer": "Stalls led to a landing [R1] [R9] [graph].",
              "reports": [{"report_id": "R1"}]}
    s = score(result, [["stall"], ["landing"]])
    assert cited_ids(result["answer"]) == {"R1", "R9"}
    assert s["cited_reports"] == 1 and s["invented_ids"] == 1
    assert s["facts_covered"] == 2


def test_cited_ids_splits_grouped_citations():
    assert cited_ids("found at inspection [A1, B2] and [C3; graph]") == {"A1", "B2", "C3"}
