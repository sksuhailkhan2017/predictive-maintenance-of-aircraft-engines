from datetime import date
from src.search.index_sdr import row_to_doc


def test_drops_nulls():
    assert row_to_doc({"report_id": "1", "part_name": None}) == {"report_id": "1"}


def test_formats_date():
    assert row_to_doc({"difficulty_date": date(2025, 1, 2)}) == {"difficulty_date": "2025-01-02"}


def test_preserves_values():
    assert row_to_doc({"report_id": "001", "part_total_time": 0}) == {"report_id": "001", "part_total_time": 0}
