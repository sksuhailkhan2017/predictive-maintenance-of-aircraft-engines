# Phase 8 - Elasticsearch over the FAA reports

## Why Elasticsearch

The FAA itself says its part names and narratives are written inconsistently. The same
problem appears as `HPT BLADE`, `HIGH PRESSURE TURBINE BLADE`, `BLDS` or `TURB BLADES`.
Exact SQL matching misses most of these. Elasticsearch adds text analysis (lower case,
stemming, synonyms), fuzzy matching and relevance ranking, so the free text becomes
searchable. The Graph RAG step (`src/rag/`) uses this index to fetch the narratives that
answer a question.

## Index `sdr_narratives`

One document per row of `lakehouse.pm.sdr_reports` (70,522 engine reports), `_id` = `report_id`.
Mapping and analyzers: `src/search/sdr_narratives_mapping.json` (`dynamic: strict`, so a
misspelled field fails loudly instead of creating a new one).

| field | type |
|---|---|
| report_id, jasc_code, engine_section, aircraft/engine make and model, part_condition, found_phase, stage_code, nature_of_condition, precaution_code | keyword (exact filters and aggregations) |
| difficulty_date | date; report_year integer; part_total_time float |
| part_name | text with the aviation analyzers, plus `part_name.raw` keyword |
| narrative, part_location | text with the aviation analyzers |

## Analyzers and synonyms

- Index time (`aviation_text`): standard tokenizer, lowercase, asciifolding, English stemmer
  (`BLADES` and `blade` become the same token).
- Search time (`aviation_search`): the same plus a `synonym_graph` filter. Synonyms only at
  search time means the list can change without re-indexing.
- Every synonym comes from an abbreviation that really appears in the narratives
  (counts of narratives using it): ENG 16,720, ACFT 6,330, EGT 3,147, ASSY 1,823,
  INSP 1,675, FCU 743, HPC 683, IFSD 570, FOD 553, VIB 524, HPT 477, LPT 405, LPC 137,
  BRG 90, BLD/BLDS 94, TURB 55, COMPR 7.
  `NR` (number) and `A/C` were left out: `NR` also means "not reported", and the
  tokenizer splits `A/C`.

`_analyze` with the search analyzer turns `HPT blade` into the tokens
`hpt high pressur turbin bld blade`.

## Run it

```
docker compose -f docker/docker-compose.yml --profile search up -d elasticsearch
docker exec -e PYTHONPATH=/opt/project pm-spark-master /opt/spark/bin/spark-submit /opt/project/src/search/index_sdr.py
docker exec pm-spark-master python3 /opt/project/src/search/run_searches.py
```
Indexing takes about a minute. Each query in `src/search/queries/` is saved with its result
summary in `reports/search/`.

## Example searches and results

| # | Question | Result |
|---|---|---|
| 1 | Do synonyms help? `HPT` without vs with the synonym list | 477 vs **584** narratives (+22%): the extra hits write "high pressure turbine" in full |
| 2 | Typos: `turbin blaed` with fuzzy matching | 5,580 hits, top hits are turbine blade separations; 1,267 of them in the turbine section |
| 3 | Narratives mentioning "compressor stall", by phase and crew action | **1,525** reports; **1,369 (90%) found in flight**; crew action: unscheduled landing 643, engine shutdown 264, aborted takeoff 230 |
| 4 | Turbine reports: conditions and reports per year | 2,072 reports; DAMAGED 439, FAILED 349, CRACKED 305, SPALLED 177, FRACTURED 114 |
| 5 | Words unusually common in compressor reports found in flight | stall, takeoff, climb, power, land, crew, vibration, cruise (`significant_text` against all compressor reports) |

Search 3 says the same thing as insight 5 from a different angle: compressor stalls are
mostly discovered by the crew in flight, not at inspection.

## Notes

- Security is switched off (`xpack.security.enabled=false`) because this is a single-laptop
  sandbox; a real deployment would enable TLS and users.
- Elasticsearch sits behind the compose profile `search`, so it only uses memory when started.
- Indexing uses only the Python standard library (`urllib`), so the shared Spark image did
  not need another package.
