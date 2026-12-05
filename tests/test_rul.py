import pytest
from pyspark.sql import SparkSession
from src.transform.nasa import add_rul

SCHEMA = "subset string, split string, unit int, cycle int"

@pytest.fixture(scope="module")
def spark():
    s = SparkSession.builder.master("local[1]").appName("test_rul").getOrCreate()
    yield s
    s.stop()

def rul_by_cycle(df):
    return {r.cycle: r.rul for r in df.orderBy("cycle").collect()}

def test_train_rul_ends_at_zero(spark):
    rows = [("FD001", "train", 1, c) for c in range(1, 6)]
    ends = spark.createDataFrame([], "subset string, unit int, rul_end int")
    out = add_rul(spark.createDataFrame(rows, SCHEMA), ends)
    assert rul_by_cycle(out) == {1: 4, 2: 3, 3: 2, 4: 1, 5: 0}

def test_test_rul_adds_file_value(spark):
    rows = [("FD001", "test", 1, c) for c in range(1, 4)]
    ends = spark.createDataFrame([("FD001", 1, 10)], "subset string, unit int, rul_end int")
    out = add_rul(spark.createDataFrame(rows, SCHEMA), ends)
    assert rul_by_cycle(out) == {1: 12, 2: 11, 3: 10}

def test_rul_is_capped(spark):
    rows = [("FD001", "train", 1, c) for c in range(1, 201)]
    ends = spark.createDataFrame([], "subset string, unit int, rul_end int")
    out = add_rul(spark.createDataFrame(rows, SCHEMA), ends)
    first = out.where("cycle = 1").first()
    assert first.rul == 199 and first.rul_capped == 125