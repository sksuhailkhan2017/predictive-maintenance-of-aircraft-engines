# FAA narrative search

Elasticsearch indexes one document per FAA report using report_id as its ID. Stemming handles plural variants, search-time synonym graphs expand aviation abbreviations, and fuzzy queries handle misspellings. The seed synonyms require verification against the full dataset; inline synonym changes require index recreation. Security is disabled for this local sandbox and the host port is bound to localhost.

## Run from repository root

```sh
docker compose -f docker/docker-compose.yml --profile search up -d elasticsearch
docker exec -e PYTHONPATH=/opt/project pm-spark-master /opt/spark/bin/spark-submit /opt/project/src/search/index_sdr.py
docker exec -w /opt/project -e PYTHONPATH=/opt/project pm-spark-master python3 -m src.search.run_searches
```

Requires the existing Iceberg table `lakehouse.pm.sdr_reports`. Index name: `sdr_narratives`. Indexing replaces the existing index. Expected full-data count from handoff: 70,522 (not yet verified).

## Mapping

- `report_id`: keyword
- `difficulty_date`: date
- `report_year`: integer
- `jasc_code`: keyword
- `engine_section`: keyword
- `aircraft_make`: keyword
- `aircraft_model`: keyword
- `engine_make`: keyword
- `engine_model`: keyword
- `part_name`: text
- `part_condition`: keyword
- `part_location`: text
- `part_total_time`: float
- `found_phase`: keyword
- `stage_code`: keyword
- `nature_of_condition`: keyword
- `narrative`: text

`part_name.raw` supports exact aggregations. `part_name` and `narrative` use aviation analyzers.

## Examples

Five query files cover synonyms, fuzzy matching, compressor stalls by phase, turbine conditions by year, and significant compressor narrative terms. Actual results and verification are written to `reports/search/` by the runner. No measured results are claimed before execution.
