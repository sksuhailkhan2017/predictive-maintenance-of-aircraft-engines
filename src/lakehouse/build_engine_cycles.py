#Build lakehouse.pm.engine_cycles from the C-MAPSS files in HDFS
from pyspark.sql import functions as F

from src.common.spark import get_spark
from src.transform.nasa import build_engine_cycles

TABLE = "lakehouse.pm.engine_cycles"


def main():
    spark = get_spark("build_engine_cycles")
    df = build_engine_cycles(spark)
    spark.sql("CREATE NAMESPACE IF NOT EXISTS lakehouse.pm")
    df.writeTo(TABLE).partitionedBy(F.col("subset")).createOrReplace()
    print(f"{TABLE}: {spark.table(TABLE).count()} rows")
    spark.stop()


if __name__ == "__main__":
    main()