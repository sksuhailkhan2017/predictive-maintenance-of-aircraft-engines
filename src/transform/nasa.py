#Cleaning and labelling of the NASA C-MAPSS files
from functools import reduce

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

RAW_DIR = "/raw/cmapss"
SUBSETS = ["FD001", "FD002", "FD003", "FD004"]
SPLITS = ["train", "test"]
SETTING_COLS = [f"setting_{i}" for i in range(1, 4)]
SENSOR_COLS = [f"sensor_{i}" for i in range(1, 22)]
RUL_CAP = 125
MULTI_REGIME = ["FD002", "FD004"]
TWO_FAULTS = ["FD003", "FD004"]

OUTPUT_COLS = (["subset", "split", "unit", "cycle"] + SETTING_COLS + SENSOR_COLS
               + ["max_cycle", "rul", "rul_capped", "regime", "fault_modes", "engine_section"])


def read_cmapss_file(spark, path, subset, split):
    #Read one space separated file into 26 typed columns
    parts = F.split(F.trim("value"), " +")
    cols = [parts[0].cast("int").alias("unit"), parts[1].cast("int").alias("cycle")]
    cols += [parts[i + 2].cast("double").alias(c) for i, c in enumerate(SETTING_COLS + SENSOR_COLS)]
    return (spark.read.text(path)
            .where(F.trim("value") != "")
            .select(F.lit(subset).alias("subset"), F.lit(split).alias("split"), *cols))


def read_cmapss(spark, raw_dir=RAW_DIR):
    #All train and test files of the four subsets in one DataFrame
    frames = [read_cmapss_file(spark, f"{raw_dir}/{split}_{s}.txt", s, split)
              for s in SUBSETS for split in SPLITS]
    return reduce(DataFrame.unionByName, frames)


def read_rul_files(spark, raw_dir=RAW_DIR):
    #True RUL of each test engine
    rows = []
    for s in SUBSETS:
        lines = [r.value.strip() for r in spark.read.text(f"{raw_dir}/RUL_{s}.txt").collect()]
        rows += [(s, i + 1, int(v)) for i, v in enumerate(v for v in lines if v)]
    return spark.createDataFrame(rows, "subset string, unit int, rul_end int")


def add_rul(df, rul_ends):
    #Add max_cycle, rul and rul_capped.

    #train: rul = max_cycle - cycle (0 at the failure cycle)
    #test:  rul = value from the RUL file + cycles left until the cut-off
    
    w = Window.partitionBy("subset", "split", "unit")
    df = df.withColumn("max_cycle", F.max("cycle").over(w))
    ends = rul_ends.withColumn("split", F.lit("test"))
    df = df.join(ends, ["subset", "split", "unit"], "left")
    left = F.col("max_cycle") - F.col("cycle")
    rul = F.when(F.col("split") == "test", F.col("rul_end") + left).otherwise(left)
    return (df.withColumn("rul", rul.cast("int"))
              .withColumn("rul_capped", F.least(F.col("rul"), F.lit(RUL_CAP)))
              .drop("rul_end"))


def _regime_key(df):
    return (df.withColumn("s1", F.round("setting_1", 0))
              .withColumn("s2", F.round("setting_2", 2))
              .withColumn("s3", F.col("setting_3")))


def add_regime(df):
    
    df = _regime_key(df)
    keys = (df.where(F.col("subset").isin(MULTI_REGIME))
              .select("s1", "s2", "s3").distinct()
              .orderBy("s1", "s2", "s3").collect())
    if len(keys) != 6:
        raise ValueError(f"expected 6 operating conditions, found {len(keys)}: {keys}")
    lookup = df.sparkSession.createDataFrame(
        [(k.s1, k.s2, k.s3, i + 1) for i, k in enumerate(keys)],
        "s1 double, s2 double, s3 double, regime_id int")
    df = df.join(F.broadcast(lookup), ["s1", "s2", "s3"], "left")
    regime = F.when(F.col("subset").isin(MULTI_REGIME), F.col("regime_id")).otherwise(F.lit(1))
    return df.withColumn("regime", regime.cast("int")).drop("s1", "s2", "s3", "regime_id")


def add_fault_columns(df):
    
    two = F.col("subset").isin(TWO_FAULTS)
    return (df.withColumn("fault_modes", F.when(two, "HPC,FAN").otherwise("HPC"))
              .withColumn("engine_section", F.when(two, "compressor_or_fan").otherwise("compressor")))


def build_engine_cycles(spark, raw_dir=RAW_DIR):
    #Full pipeline from raw files to the engine_cycles table layout.
    df = read_cmapss(spark, raw_dir)
    df = add_rul(df, read_rul_files(spark, raw_dir))
    df = add_regime(df)
    df = add_fault_columns(df)
    return df.select(*OUTPUT_COLS)