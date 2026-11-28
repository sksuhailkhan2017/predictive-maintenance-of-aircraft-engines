# Predictive Maintenance of Aircraft Engines

DS8003 Management of Big Data and Tools, Toronto Metropolitan University, Fall 2026.

Can engine sensor trends show when an engine is degrading, and can real-world maintenance
reports show what is most likely failing, so that engine maintenance can be scheduled by
condition rather than by the calendar?

## Questions

1. **When:** how early does degradation become visible in the sensors an engine already carries?
2. **What:** in real fleets, which engine sections and parts fail, at what service age, and are
   they caught in flight or at inspection?
3. **Bridge:** how do the two connect through a shared engine-section vocabulary?

## Dataset used

| Source | Description |
|---|---|
| NASA C-MAPSS (FD001-FD004) | Simulated turbofan run-to-failure data, 21 sensors per cycle |
| NASA N-CMAPSS DS01 | Run-to-failure simulation under real flight conditions, 1 Hz sampling |
| FAA Service Difficulty Reports | Real defect reports filed by operators and repair stations, 2000-2025 |

Raw data is not stored in this repository. See `docs/data-sources.md`.

## Architecture

- HDFS stores raw and processed data. 
- MapReduce produces dataset statistics.
- Spark cleans the NASA data, labels Remaining Useful Life, and writes an Iceberg table.
- Spark parses the FAA reports, maps JASC codes to engine sections, and writes a second Iceberg table.
- Spark SQL answers the analysis questions over both tables.
- Neo4j holds a knowledge graph of engine section, part, condition and action.
- Elasticsearch indexes the free-text report narratives.

## Quick start

To be added.

## Results

To be added.

## Team

Suhail Khan, Toqa Alshwatreh, Impana Varadaraju, Aashi Arora.
Instructor: Dr. Roy Kucukates.