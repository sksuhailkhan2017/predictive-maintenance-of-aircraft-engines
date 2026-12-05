"""Mapper for the dataset statistics job (Hadoop Streaming).

Reads lines from /raw/cmapss and /raw/sdr and emits "<kind>|<stat>|<group>\t<value>".
kind is "sum" or "max" and tells the reducer how to combine the values.
"""
import csv
import os
import sys

csv.field_size_limit(10**8)

SDR_COLUMNS = 76  # every yearly SDR file has the same 76 columns
DATE, JASC, STAGE = 1, 9, 17
# columns we report completeness for (name -> position in the SDR header)
KEY_COLUMNS = {
    "DifficultyDate": 1, "JASCCode": 9, "StageOfOperationCode": 17, "HowDiscoveredCode": 18,
    "AircraftMake": 20, "AircraftTotalTime": 23, "EngineMake": 25, "EngineModel": 26,
    "PartName": 36, "PartCondition": 39, "PartTotalTime": 41, "Discrepancy": 75,
}


def emit(kind, stat, group, value=1):
    print(f"{kind}|{stat}|{group}\t{value}")


def map_cmapss(line, name):
    parts = line.split()
    if len(parts) == 26:
        emit("sum", "cmapss_rows", name)
        # the highest cycle per engine is its life (train) or its cut-off point (test)
        emit("max", "cmapss_engine_cycles", f"{name}|{int(parts[0]):03d}", int(parts[1]))
    elif len(parts) == 1:
        emit("sum", "cmapss_rul_values", name)


def map_sdr(line):
    fields = next(csv.reader([line]))
    if not fields or fields[0] == "OperatorControlNumber":
        return  # header row of a yearly file
    if len(fields) < SDR_COLUMNS:
        # a narrative with a line break continues on the next physical line
        emit("sum", "sdr_continuation_lines", "all")
        return
    year = fields[DATE][-4:]
    jasc = fields[JASC].strip()[:4]
    emit("sum", "sdr_reports_per_year", year)
    emit("sum", "sdr_jasc_chapter", jasc[:2] or "none")
    for name, i in KEY_COLUMNS.items():
        if not fields[i].strip():
            emit("sum", "sdr_empty_values", name)
    if jasc.isdigit() and 7100 <= int(jasc) <= 8099:
        emit("sum", "sdr_engine_reports_per_year", year)
        emit("sum", "sdr_engine_jasc_code", jasc)
        emit("sum", "sdr_engine_stage", fields[STAGE].strip() or "none")


def main():
    path = os.environ.get("mapreduce_map_input_file", "")
    name = os.path.basename(path).rsplit(".", 1)[0]
    is_cmapss = "/cmapss/" in path
    for line in sys.stdin:
        line = line.rstrip("\r\n")
        if not line.strip():
            continue
        if is_cmapss:
            map_cmapss(line, name)
        else:
            map_sdr(line)


if __name__ == "__main__":
    main()
