# Phase 8 - Elasticsearch over the FAA narratives

## Why Elasticsearch

The FAA itself says its part names and narratives are written inconsistently. The same
problem appears as `HPT BLADE`, `HIGH PRESSURE TURBINE BLADE` or `TURBINE BLADES`, and
mechanics use abbreviations (`EGT`, `ASSY`, `FOD`). Exact SQL matching misses most of that.
Elasticsearch indexes one document per FAA report using `report_id` as its ID. Stemming
handles plural variants, search-time synonym graphs expand aviation abbreviations, and fuzzy
queries handle misspellings. The Graph RAG step (`src/rag/`) uses this index to fetch the
narratives that answer a question (through the small client in `src/search/es.py`).

Security is disabled for this local sandbox and the host port is bound to localhost
(`127.0.0.1:9200`). Elasticsearch sits behind the compose profile `search`, so it only uses
memory when started.

## Run from repository root

```sh
docker compose -f docker/docker-compose.yml --profile search up -d elasticsearch
docker exec -e PYTHONPATH=/opt/project pm-spark-master /opt/spark/bin/spark-submit /opt/project/src/search/index_sdr.py
docker exec -w /opt/project -e PYTHONPATH=/opt/project pm-spark-master python3 -m src.search.run_searches
```

Requires the Iceberg table `lakehouse.pm.sdr_reports`. Index name: `sdr_narratives`.
Indexing replaces the existing index and checks that the document count matches the rows sent.
Inline synonym changes require index recreation.

## Mapping (`src/search/sdr_narratives_mapping.json`)

| field | type |
|---|---|
| report_id, jasc_code, engine_section, aircraft_make, aircraft_model, engine_make, engine_model, part_condition, found_phase, stage_code, nature_of_condition | keyword |
| difficulty_date | date |
| report_year | integer |
| part_total_time | float |
| part_name | text (aviation analyzers) + `part_name.raw` keyword for exact aggregations |
| part_location, narrative | text (aviation analyzers) |

Analyzers: `aviation_index` (standard tokenizer, lowercase, asciifolding, stemmer) at index
time and `aviation_search` (the same plus the `aviation_synonyms` synonym graph) at search time.

## Verified results (full data, 70,522 documents)

Measured on 2026-12-08 with `run_searches`; raw responses are in `reports/search/`.

Synonym check (`reports/search/verification.json`): every seed synonym occurs in the data,
counted as phrase matches without synonyms.

| rule | abbreviation | written out |
|---|---:|---:|
| hpt, high pressure turbine | 477 | 128 |
| lpt, low pressure turbine | 405 | 77 |
| hpc, high pressure compressor | 683 | 104 |
| lpc, low pressure compressor | 137 | 50 |
| brg, bearing | 98 | 2,245 |
| assy, assembly | 1,928 | 1,915 |
| egt, exhaust gas temperature | 3,146 | 70 |
| fod, foreign object damage | 558 | 50 |

`_analyze` with the search analyzer turns `HPT blade` into `high hpt pressur turbin blade`.

| # | Query | Result |
|---|---|---|
| 1 | `high pressure turbine blade` (all words, synonyms on) | 273 reports, top hits are turbine blade reports, including ones that only say `HPT` |
| 2 | `turbin blaed` with fuzzy matching | 58 reports despite both typos; top hit TURBINE BLADES |
| 3 | phrase "compressor stall", by phase | **1,525** reports; **1,369 (90%) found in flight**, 28 at inspection |
| 4 | turbine section: conditions and reports per year | 2,072 reports; DAMAGED 439, FAILED 349, CRACKED 305, SPALLED 177, FRACTURED 114 |
| 5 | words unusual in compressor reports found in flight (`significant_text`) | takeoff, stall, climb, crew, power, land, vibration, cruise |

Query 3 confirms insight 5 from a different angle: compressor stalls are mostly discovered
by the crew in flight, not at inspection.
