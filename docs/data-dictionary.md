# Data dictionary

Both tables are Iceberg tables in the catalog `lakehouse`, namespace `pm`, stored on HDFS
under `/warehouse/pm/`. Built by `src/lakehouse/build_engine_cycles.py` and
`src/lakehouse/build_sdr_reports.py`.

## lakehouse.pm.engine_cycles

One row per engine per flight cycle (NASA C-MAPSS). 265,256 rows, partitioned by `subset`.

| column | type | meaning |
|---|---|---|
| subset | string | FD001 .. FD004 |
| split | string | `train` (run to failure) or `test` (cut off before failure) |
| unit | int | engine id, unique within subset + split |
| cycle | int | flight cycle, starts at 1 |
| setting_1 .. setting_3 | double | operating settings (altitude, Mach number, throttle) |
| sensor_1 .. sensor_21 | double | sensor readings (temperatures, pressures, speeds, flows) |
| max_cycle | int | last cycle in the file for this engine: failure (train) or cut-off (test) |
| rul | int | remaining useful life. Train: `max_cycle - cycle`. Test: RUL file value + `max_cycle - cycle` |
| rul_capped | int | `least(rul, 125)` |
| regime | int | operating condition 1-6 for FD002/FD004 (from rounded settings), 1 for FD001/FD003 |
| fault_modes | string | `HPC` (FD001/FD002) or `HPC,FAN` (FD003/FD004) |
| engine_section | string | `compressor` (FD001/FD002) or `compressor_or_fan` (FD003/FD004) |

Sensor names used in the insights (from the C-MAPSS paper): sensor_2 T24 LPC outlet temp,
sensor_3 T30 HPC outlet temp, sensor_4 T50 LPT outlet temp, sensor_7 P30 HPC outlet pressure,
sensor_8 Nf fan speed, sensor_9 Nc core speed, sensor_11 Ps30 HPC static pressure,
sensor_12 phi fuel flow / Ps30, sensor_13 NRf corrected fan speed, sensor_14 NRc corrected
core speed, sensor_15 BPR bypass ratio, sensor_17 htBleed bleed enthalpy, sensor_20 W31 HPT
coolant bleed, sensor_21 W32 LPT coolant bleed.

## lakehouse.pm.sdr_reports

One row per engine-related FAA Service Difficulty Report (JASC 7100-8099), 2000-2025.
70,522 rows, partitioned by `report_year`, deduplicated on `report_id`.

| column | type | source / rule |
|---|---|---|
| report_id | string | `OperatorControlNumber` |
| difficulty_date | date | `DifficultyDate` (MM/dd/yyyy) |
| report_year | int | year of `difficulty_date` |
| jasc_code | string | first 4 characters of `JASCCode` |
| jasc_chapter | string | first 2 characters of `jasc_code` |
| engine_section | string | fan, compressor, combustor, turbine, inlet, other_engine ([mapping](jasc-section-mapping.md)) |
| aircraft_make, aircraft_model | string | `AircraftMake`, `AircraftModel` |
| engine_make, engine_model | string | `EngineMake`, `EngineModel` |
| part_name, part_condition, part_location | string | trimmed, upper case |
| part_total_time | double | hours on the part; null when empty or not a number |
| aircraft_total_time | double | hours on the airframe; null when empty or not a number |
| stage_code | string | `StageOfOperationCode` |
| found_phase | string | `inspection` (IN), `in_flight` (TO, CL, CR, DE, AP, LD, HO and mission codes), `ground` (TX), `unknown` |
| how_discovered_code | string | `HowDiscoveredCode` |
| nature_of_condition | string | `NatureOfConditionA` (what happened, e.g. E vibration, R power loss) |
| narrative | string | `Discrepancy` (free text) |
| precaution_code | string | `PrecautionaryProcedureA` (what the crew did, e.g. A unscheduled landing, E engine shutdown) |

## Derived stores

- Elasticsearch index `sdr_narratives`: one document per `sdr_reports` row, see [search.md](search.md).
- Neo4j graph: Report, Section, Part, Condition, Nature, Action, EngineModel, NasaSubset, Sensor,
  see [graph-model.md](graph-model.md).
- Insight result tables `lakehouse.pm.insight_01 ... _06` and TSVs in `reports/insights/`.
