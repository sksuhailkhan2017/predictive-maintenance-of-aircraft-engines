#Build lakehouse.pm.sdr_reports from the FAA SDR files in HDFS
from pyspark.sql import functions as F

from src.common.spark import get_spark
from src.transform.faa import build_sdr_reports

TABLE = "lakehouse.pm.sdr_reports"


def main():
    spark = get_spark("build_sdr_reports")
    df = build_sdr_reports(spark)
    spark.sql("CREATE NAMESPACE IF NOT EXISTS lakehouse.pm")
    df.writeTo(TABLE).partitionedBy(F.col("report_year")).createOrReplace()
    print(f"{TABLE}: {spark.table(TABLE).count()} rows")
    spark.stop()


if __name__ == "__main__":
    main()