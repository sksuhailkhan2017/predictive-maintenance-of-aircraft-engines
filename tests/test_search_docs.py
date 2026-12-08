import json
from datetime import date

from src.search.index_sdr import bulk_body, row_to_doc

ROW = {
    "report_id": " 2019-04471 ",
    "difficulty_date": date(2019, 1, 4),
    "report_year": 2019,
    "engine_section": "compressor",
    "part_name": "ENGINE",
    "part_total_time": None,
    "engine_model": "",
    "narrative": "CLIMBING THROUGH 30,000, 2 BANGS HEARD",
}


def test_row_to_doc_formats_date_and_drops_empty_fields():
    doc = row_to_doc(ROW)
    assert doc["report_id"] == "2019-04471"
    assert doc["difficulty_date"] == "2019-01-04"
    assert "part_total_time" not in doc
    assert "engine_model" not in doc
    assert doc["narrative"].startswith("CLIMBING")


def test_bulk_body_pairs_action_and_document_lines():
    body = bulk_body([row_to_doc(ROW)])
    lines = body.splitlines()
    assert body.endswith("\n")
    assert len(lines) == 2
    assert json.loads(lines[0]) == {"index": {"_index": "sdr_narratives", "_id": "2019-04471"}}
    assert json.loads(lines[1])["engine_section"] == "compressor"
