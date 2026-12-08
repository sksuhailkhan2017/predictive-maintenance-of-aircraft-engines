# Phase 9 - Neo4j Graph Analysis

## Why we used Neo4j
The Neo4j graph links the two sources of information: the FAA Service Difficulty Reports and the NASA C-MAPSS simulations. The linking object is the engine section. The C-MAPSS simulations produce sensor readings that we used to measure how early a warning appears before simulated engine failure. The parts, conditions and crew actions appear in the FAA reports. The NASA side shows sensors that were indicative of a problem ahead of time and how many cycles of lead time they provided.

## How the graph is set up

```text
Report - [:IN_SECTION]-> Section -[:HAS_PART]-> Part
Report - [:ABOUT_PART]-> Part
Report - [:PART_WAS]-> Condition
Report - [:SHOWED]-> Nature
Report - [:LED_TO]-> Action
Report - [:ON_ENGINE]-> EngineModel
NasaSubset -[:DEGRADES]-> Section
Sensor -[:WARNS]-> Section
```

`HAS_PART` relates to how many FAA reports for a specific section and part are stored. `WARNS` stores the NASA subset, median lead cycles and percentage of engines that triggered an alarm. FD001 and FD002 point to the compressor. FD003 and FD004 point to both the compressor and fan.
The resulting graph contains 70,522 Report nodes. Each HAS_PART relationship stores the number of FAA reports for a specific section and part. There are 84 WARNS relationships, with 56 of those connecting to the compressor and 28 connecting to the fan. For FD003 and FD004, the same subset-level warning metrics appear under both the compressor and fan.

## Load and query

From the repository root, start Neo4j using the Docker Compose 'graph' profile. The spark stack must be running with the rebuilt `lakehouse.pm.sdr_reports` table containing `precaution_code` and the two NASA insight tables populated.

Run the loader:

```bash
docker exec -it pm-spark-master bash -c '
    read -rsp "Neo4j password: " NEO4J_PASSWORD && printf "\n" &&
    export NEO4J_PASSWORD PYTHONPATH=/opt/project && 
    exec /opt/spark/bin/spark-submit /opt/project/src/graph/load_graph.py
'
```

Run the five queries and export the results:

```bash
docker exec -it pm-spark-master python3 /opt/project/src/graph/run_queries.py
```

The exporter reads `src/graph/queries.cypher` and writes one TSV per query to `reports/graph/`.

## Results

### 1. Most reported parts by section

| Section | Top five reported part labels and counts |
|---|---|
| Combustor | COMBUSTION LINER (49), COMBUST CHAMBER (40), COMBUSTION CASE (26), CASE (24), LINER (17) |
Compressor | COMPRESSOR (859), BLADE (673), BLADES (148), ENGINE (135), BEARING (85) |
| Fan | BLADE (209), FAN BLADE (188), SPACER (74), SHIM (70), FAN (61) |
Inlet | BLADE (164), SPINNER (134), SHIM(83), SPACER (83), PANEL(67) |
Other engine | ENGINE (10,846), PUMP (1,285), OIL SYSTEM (1,187), BLEED VALVE (1,081), FUEL CONTROL (1,058) |
| Turbine | TURBINE BLADES (347), BEARING (247), BLADE (241), TURBINE (204), TURBINE WHEEL (168) |

We kept the part labels from the cleaned FAA data, so labels such as `BLADE` and `BLADES` are counted separately. [Query_1_results](../reports/graph/1.tsv)

### 2. most common compressor part, condition and action combinations

| Part | Condition | Recorded action | Reports |
|---|---|---|---:|
| COMPRESSOR | STALLED | Unscheduled landing | 197 |
| BLADE | DAMAGED | None (code K) | 149 |
| COMPRESSOR | STALLED | Engine shutdown | 86 |
| COMPRESSOR | STALLED | Aborted takeoff | 82 |
| COMPRESSOR | STALLED | Other | 82 |

A stalled compressor followed by an unscheduled landing was the most common combination. Compressor stalls also appeared among the leading combinations for engine shutdown and aborted takeoff. [Full_results](../reports/graph/2.tsv)

### 3. Engine models with the most turbine reports

| Engine model | Turbine reports | Shutdown reports | Shutdown share |
|---|---:|---:|---:|
| ALLSN 250C47B | 210 | 5 | 2.38% |
| ALLSN 250C20B | 56 | 6 | 10.71% |
| PWA PT6A67D | 55 | 11 | 20.00% |
| LYC LTS101650B1 | 50 | 0 | 0.00% |
| CFMINT CFM567B27 | 48 | 0 | 0.00% |

The ALLSN 250C47B had the most turbine reports. Five of its 210 reports recorded an engine shutdown. The percentages use each model's turbine reports as the denominator, so they describe the reports in this dataset. [Full_results](../reports/graph/3.tsv)

### 4. Leading conditions in reports with unscheduled landings

| Section | Most frequent recorded nature | Reports |
|---|---|---:|
| Combustor | Warning indication and partial RPM or power loss (tie) | 6 each |
| Compressor | Partial RPM or power loss | 300 |
| Fan | Vibration or buffet | 73 |
| Inlet | Foreign object damage and vibration or buffet (tie) | 15 each |
| Other engine | Warning indication | 4,049 |
| Turbine | Engine stoppage | 52 |

The leading recorded condition varied by section. Partial RPM or power loss led for the compressor, vibration or buffet led for the fan and engine stoppage led for the turbine. [Full_results](../reports/graph/4.tsv)

### 5. NASA sensor warnings and reported FAA parts by section

| Section | NASA subset | Sensor with the longest median lead | Median lead | Engine alarmed (%) | Most reported FAA part label |
|---|---|---|---:|---:|---|
| Compressor | FD001 | sensor_9, Nc core speed | 65 cycles | 66.0% | COMPRESSOR (859) |
| Compressor | FD002 | sensor_9, Nc core speed | 58 cycles | 63.5% | COMPRESSOR (859) |
| Compressor | FD003 | sensor_14, NRc corrected core speed | 78 cycles | 85.0% | COMPRESSOR (859) |
| Compressor | FD004 | sensor_14, NRc corrected core speed | 76 cycles | 83.9% | COMPRESSOR (859) |
| Fan | FD003 | sensor_14, NRc corrected core speed | 78 cycles | 85.0% | BLADE (209) |
| Fan | FD004 | sensor_14, NRc corrected core speed | 76 cycles | 83.9% | BLADE (209) |

The FD003 and FD004 warning metrics appear under both sections because the graph links those simulation subsets to both the compressor and fan. The section-level link places the NASA warning results alongside the FAA part counts. The part counts come from FAA reports and the lead times come from the simulation. [Full_results](../reports/graph/5.tsv)
