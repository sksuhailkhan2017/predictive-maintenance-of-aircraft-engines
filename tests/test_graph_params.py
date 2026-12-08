from src.graph.load_graph import row_to_params

SAMPLE_REPORT = {
    "report_id": "TEST-001",
    "report_year": 2025,
    "found_phase": "in_flight",
    "stage_code": "CR",
    "part_total_time": 8000.0,
    "engine_section": "turbine",
    "part_name": " TURBINE BLADE ",
    "part_condition": "CRACKED",
    "nature_of_condition": "E",
    "precaution_code": " E ",
    "engine_make": "CFMINT",
    "engine_model": "CFM567B27E",
}

def test_row_to_params_maps_report_fields():
    params = row_to_params(SAMPLE_REPORT)

    assert params["id"] == "TEST-001"
    assert params["section"] == "turbine"
    assert params["part"] == "TURBINE BLADE"
    assert params["part_hours"] == 8000.0
    assert params["action_code"] == "E"
    assert params["engine_name"] == "CFMINT CFM567B27E"

def test_row_to_params_handles_missing_graph_links():
    row = {
        **SAMPLE_REPORT,
        "part_name": " UNKNOWN ",
        "engine_model": " ",
        "precaution_code": "0",
    }

    params = row_to_params(row)

    assert params["id"] == "TEST-001"
    assert params["part"] is None
    assert params["engine_name"] is None
    assert params["action_code"] == "0"