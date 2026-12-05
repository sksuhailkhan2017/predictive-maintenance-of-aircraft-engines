import pytest
from pyspark.sql import SparkSession
from src.transform.faa import add_engine_section, add_found_phase

@pytest.fixture(scope="module")
def spark():
    s = SparkSession.builder.master("local[1]").appName("test_jasc").getOrCreate()
    yield s
    s.stop()

def section(spark, jasc, part_name, part_location="UNKNOWN"):
    df = spark.createDataFrame([(jasc, part_name, part_location)],
                               "jasc_code string, part_name string, part_location string")
    return add_engine_section(df).first().engine_section

def test_fan_blade_is_fan(spark):
    assert section(spark, "7230", "FAN BLADE") == "fan"

def test_fan_in_location_is_fan(spark):
    assert section(spark, "7200", "BLADE", "FAN SECTION") == "fan"

def test_compressor_disk(spark):
    assert section(spark, "7230", "DISK") == "compressor"

def test_combustor(spark):
    assert section(spark, "7240", "LINER") == "combustor"

def test_turbine(spark):
    assert section(spark, "7250", "BLADE") == "turbine"

def test_inlet(spark):
    assert section(spark, "7220", "INLET CASE") == "inlet"

def test_fuel_system_is_other(spark):
    assert section(spark, "7310", "FAN") == "other_engine"

def test_missing_part_name(spark):
    assert section(spark, "7230", None, None) == "compressor"

def test_found_phase(spark):
    codes = ["IN", "CR", "TO", "TX", "NR", None]
    df = spark.createDataFrame([(c,) for c in codes], "stage_code string")
    got = [r.found_phase for r in add_found_phase(df).collect()]
    assert got == ["inspection", "in_flight", "in_flight", "ground", "unknown", "unknown"]