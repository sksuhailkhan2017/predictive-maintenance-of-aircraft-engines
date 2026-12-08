# Predictive Maintenance of Aircraft Engines

DS8003 Management of Big Data and Tools, Toronto Metropolitan University, Fall 2026, Group 9.

Can engine sensor trends show **when** an engine is degrading, and can real maintenance
reports show **what** is most likely failing, so that engine maintenance can be scheduled by
condition rather than by the calendar?

- **When:** NASA C-MAPSS simulated turbofans run until they fail, with 21 sensors per flight
  cycle. How many cycles before failure does each sensor start to warn?
- **What:** FAA Service Difficulty Reports 2000-2025 (1.5 million reports, 70,522 about
  engines). Which sections and parts fail, at what age, and are they caught in flight or at
  inspection?
- **Bridge:** the two sources share no engine ids. Both tables carry an `engine_section`
  column (fan, compressor, combustor, turbine), and a Neo4j graph plus Graph RAG answer
  questions across both.

## Results in one table

| # | Finding |
|---|---|
| 1 | sensor_11 (Ps30, compressor exit static pressure) warns on **100% of engines, a median of ~40 cycles** before failure. Sensors that warn earlier (sensor_9, 65 cycles) miss a third of the engines. |
| 2 | Under six flight conditions (FD002, FD004) raw sensors warn on **0%** of engines; normalising each sensor per operating regime brings sensor_11 back to **100%**. |
| 3 | What fails: compressor **stalls**, cracked combustor **liners**, damaged turbine **blades**, debonded fan **spacers**. |
| 4 | Turbine parts fail youngest (median **3,129 h** on the part), compressor **8,976 h**, fan **19,321 h** (part hours are recorded in about 30% of reports). |
| 5 | **54%** of compressor problems with a known phase are found **in flight**; fan 28%, inlet 12% (found at inspection instead). |
| Bridge | The section that wears visibly ~40 cycles ahead in the simulation (compressor) is the one real fleets most often catch only in flight: a case for condition-based maintenance. The most common chain in the graph is COMPRESSOR -> STALLED -> unscheduled landing (197 reports). |

Details and queries: [docs/insights.md](docs/insights.md). Figures: [reports/figures/](reports/figures/).

## Architecture

```
NASA C-MAPSS (12 text files)     FAA SDR (26 yearly CSVs)
              \                    /
               HDFS /raw  ----------------->  MapReduce: dataset statistics
                    |
                  Spark  (clean, RUL labels, regimes, JASC -> engine_section)
                    |
     Iceberg on HDFS: lakehouse.pm.engine_cycles, lakehouse.pm.sdr_reports
          |                    |                         |
   Spark SQL insights    Elasticsearch            Neo4j knowledge graph
   (5 insights)          (narrative search)       (section-part-condition-action,
                               \                   NASA warning sensors)
                                \                 /
                          Graph RAG (Gemini) + Streamlit demo
```

| Tool | Course lecture | Used for |
|---|---|---|
| HDFS + MapReduce (Hadoop Streaming) | 3 | raw data store; dataset statistics |
| Apache Iceberg (Hadoop catalog on HDFS) | 4 | the two lakehouse tables, snapshots, time travel, schema evolution |
| Spark 3.5 | 5 | cleaning, RUL and regime labelling, JASC mapping |
| Spark SQL | 7 | the five insights |
| Neo4j | 8 | knowledge graph and multi-hop Cypher queries |
| Elasticsearch, Graph RAG, Streamlit | (extra) | free-text search, question answering, demo |

## Repository layout

```
docker/          compose stack: HDFS, Spark (+Iceberg), Neo4j, Elasticsearch, demo
scripts/         data download
src/ingestion/   raw files -> HDFS
mapreduce/       statistics job (mapper, reducer, runner)
src/transform/   NASA and FAA cleaning and labelling
src/lakehouse/   build the two Iceberg tables
src/analytics/   run the insight queries, draw the figures
sql/             insight queries and the Iceberg features demo
src/search/      Elasticsearch mapping, indexing, example searches
src/graph/       Neo4j schema, loader, Cypher queries
src/rag/         Graph RAG and its evaluation
src/app/         Streamlit demo
tests/           pytest (RUL, JASC mapping, graph, search, RAG)
docs/            setup, data sources, data dictionary, insights, decisions, per-phase notes
reports/         statistics, insight results, figures, search, graph and RAG outputs
```

## Quick start

Full setup and troubleshooting: [docs/setup.md](docs/setup.md). Everything runs in Docker;
the only host requirement is Docker Desktop (WSL 2 on Windows, about 10 GB of RAM for WSL).

```powershell
# 1. configure: copy docker/.env.example to docker/.env and fill DATA_DIR, NEO4J_PASSWORD, GEMINI_API_KEY
# 2. Iceberg runtime jar into docker/jars/ (see docs/setup.md), then start the core stack
docker compose -f docker/docker-compose.yml up -d --build

# 3. data -> HDFS
.\scripts\download_data.ps1 -DataDir "E:\DS8003-data\raw"
.\src\ingestion\load_to_hdfs.ps1

# 4. statistics, tables, insights, figures
.\mapreduce\run_stats.ps1
docker exec -e PYTHONPATH=/opt/project pm-spark-master /opt/spark/bin/spark-submit /opt/project/src/lakehouse/build_engine_cycles.py
docker exec -e PYTHONPATH=/opt/project pm-spark-master /opt/spark/bin/spark-submit /opt/project/src/lakehouse/build_sdr_reports.py
docker exec -e PYTHONPATH=/opt/project pm-spark-master /opt/spark/bin/spark-submit /opt/project/src/analytics/run_insights.py
docker exec pm-spark-master python3 /opt/project/src/analytics/make_figures.py

# 5. search, graph, rag (see docs/search.md, docs/graph-model.md, docs/rag.md)
docker compose -f docker/docker-compose.yml --profile search --profile graph up -d
docker exec -e PYTHONPATH=/opt/project pm-spark-master /opt/spark/bin/spark-submit /opt/project/src/search/index_sdr.py

# 6. demo at http://localhost:8501
docker compose -f docker/docker-compose.yml --profile demo up -d --build demo
```

Tests:
```powershell
docker run --rm -v "${PWD}:/opt/project:ro" -w /opt/project -e PYTHONDONTWRITEBYTECODE=1 `
  -e PYTHONPATH=/opt/project:/opt/spark/python:/opt/spark/python/lib/py4j-0.10.9.7-src.zip `
  --entrypoint python3 pm-spark:3.5.9 -m pytest -q -p no:cacheprovider tests
```

## Documentation

| Doc | Contents |
|---|---|
| [docs/setup.md](docs/setup.md) | environment, ports, profiles, troubleshooting |
| [docs/data-sources.md](docs/data-sources.md) | where each dataset comes from, sizes, known issues |
| [docs/data-dictionary.md](docs/data-dictionary.md) | every column of both Iceberg tables |
| [docs/insights.md](docs/insights.md) | the five insights with queries, numbers and figures |
| [docs/jasc-section-mapping.md](docs/jasc-section-mapping.md) | FAA JASC code to engine section |
| [docs/search.md](docs/search.md) | Elasticsearch index, analyzers, verified searches |
| [docs/graph-model.md](docs/graph-model.md) | Neo4j graph model and Cypher results |
| [docs/rag.md](docs/rag.md) | Graph RAG design and evaluation |
| [docs/decisions/](docs/decisions/) | ADR-001 Iceberg catalog, ADR-002 engine_section vocabulary |

## Team

Suhail Khan, Toqa Alshwatreh, Impana Varadaraju, Aashi Arora. Instructor: Dr. Roy Kucukates.

| Area | Owner |
|---|---|
| Docker stack, ingestion, MapReduce statistics, Graph RAG, demo, documentation | Suhail Khan |
| Iceberg tables (NASA and FAA pipelines), Iceberg features demo, Spark SQL insights | Impana Varadaraju |
| Elasticsearch index and searches | Toqa Alshwatreh |
| Neo4j knowledge graph | Aashi Arora |

## Limitations and future work

- NASA N-CMAPSS DS01 (7.6 M rows, real flight profiles) was planned but not loaded: one
  15.7 GB archive for all subsets did not fit the timeline. It is the natural next dataset.
- The bridge is at section level only; the sources share no engine ids, models or dates.
- FAA part names are free text (`BLADE` vs `BLADES`) and part hours are filled in about 30%
  of engine reports; FD003/FD004 do not say which engine has which fault mode.
- Graph RAG answers are checked automatically for invented citations and key facts, not for
  every number; numbers should be checked against `reports/insights/`.
- The stack runs on one laptop (single datanode, Hadoop catalog); production would use a
  multi-node cluster and a REST or Nessie Iceberg catalog.
