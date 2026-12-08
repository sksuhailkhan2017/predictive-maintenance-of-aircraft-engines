#Parsing and labelling of the FAA Service Difficulty Reports
from pyspark.sql import functions as F

RAW_DIR = "/raw/sdr"
JASC_MIN, JASC_MAX = "7100", "8099"

# stage of operation codes, from the FAA SDRS look-up tables
INSPECTION_CODES = ["IN"]
IN_FLIGHT_CODES = ["TO", "CL", "CR", "DE", "AP", "LD", "HO",
                   "AA", "AB", "AG", "EX", "FF", "MS"]
GROUND_CODES = ["TX"]

OUTPUT_COLS = ["report_id", "difficulty_date", "report_year", "jasc_code", "jasc_chapter",
               "engine_section", "aircraft_make", "aircraft_model", "engine_make", "engine_model",
               "part_name", "part_condition", "part_location", "part_total_time",
               "aircraft_total_time", "stage_code", "found_phase", "how_discovered_code",
               "nature_of_condition", "narrative", "precaution_code"]


def read_sdr(spark, raw_dir=RAW_DIR):
    return (spark.read.option("header", True)
            .option("multiLine", True)
            .option("quote", '"')
            .option("escape", '"')
            .csv(raw_dir))


def _upper(col):
    return F.upper(F.trim(F.col(col)))


def _number(col):
    """Cast to double, null if empty or not a plain number."""
    v = F.trim(F.col(col))
    return F.when(v.rlike(r"^[0-9]+(\.[0-9]+)?$"), v.cast("double"))


def select_columns(df):
    #Rename and type the columns we keep
    date = F.to_date(F.trim("DifficultyDate"), "MM/dd/yyyy")
    jasc = F.substring(F.trim("JASCCode"), 1, 4)
    return df.select(
        F.trim("OperatorControlNumber").alias("report_id"),
        date.alias("difficulty_date"),
        F.year(date).alias("report_year"),
        jasc.alias("jasc_code"),
        F.substring(jasc, 1, 2).alias("jasc_chapter"),
        F.trim("AircraftMake").alias("aircraft_make"),
        F.trim("AircraftModel").alias("aircraft_model"),
        F.trim("EngineMake").alias("engine_make"),
        F.trim("EngineModel").alias("engine_model"),
        _upper("PartName").alias("part_name"),
        _upper("PartCondition").alias("part_condition"),
        _upper("PartLocation").alias("part_location"),
        _number("PartTotalTime").alias("part_total_time"),
        _number("AircraftTotalTime").alias("aircraft_total_time"),
        _upper("StageOfOperationCode").alias("stage_code"),
        _upper("HowDiscoveredCode").alias("how_discovered_code"),
        F.trim("NatureOfConditionA").alias("nature_of_condition"),
        F.col("Discrepancy").alias("narrative"),
        F.trim("PrecautionaryProcedureA").alias("precaution_code"),
    )


def filter_engine_reports(df):
    is_engine = F.col("jasc_code").rlike("^[0-9]{4}$") & F.col("jasc_code").between(JASC_MIN, JASC_MAX)
    return (df.where(is_engine & F.col("report_id").isNotNull())
              .dropDuplicates(["report_id"]))


def add_engine_section(df):
    j = F.col("jasc_code")
    fan_text = F.col("part_name").contains("FAN") | F.col("part_location").contains("FAN")
    section = (F.when(j.startswith("72") & fan_text, "fan")
                .when(j.startswith("723"), "compressor")
                .when(j.startswith("724"), "combustor")
                .when(j.startswith("725"), "turbine")
                .when(j.startswith("722"), "inlet")
                .otherwise("other_engine"))
    return df.withColumn("engine_section", section)


def add_found_phase(df):
    #Group the stage of operation code into inspection / in_flight / ground / unknown
    s = F.col("stage_code")
    phase = (F.when(s.isin(INSPECTION_CODES), "inspection")
              .when(s.isin(IN_FLIGHT_CODES), "in_flight")
              .when(s.isin(GROUND_CODES), "ground")
              .otherwise("unknown"))
    return df.withColumn("found_phase", phase)


def clean_sdr(df):
    #From raw CSV rows to the sdr_reports table layout
    df = filter_engine_reports(select_columns(df))
    df = add_found_phase(add_engine_section(df))
    return df.select(*OUTPUT_COLS)


def build_sdr_reports(spark, raw_dir=RAW_DIR):
    return clean_sdr(read_sdr(spark, raw_dir))