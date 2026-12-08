# Data sources

All data is public U.S. government data. Raw files never go into git; `scripts/download_data.ps1`
downloads them and `src/ingestion/load_to_hdfs.ps1` copies them into HDFS `/raw`.
Downloaded on 2026-12-04.

## NASA C-MAPSS turbofan degradation (the "when")

- Saxena, A., Goebel, K., Simon, D. and Eklund, N. (2008). Damage Propagation Modeling for
  Aircraft Engine Run-to-Failure Simulation. PHM08, Denver.
- Description: https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data
- Downloaded from: https://data.nasa.gov/docs/legacy/CMAPSSData.zip (12.4 MB).
  The NASA PCoE mirror (`phm-datasets.s3.amazonaws.com/NASA/6. Turbofan ...zip`) answered
  200 on 2026-12-01 and 403 from 2026-12-02 on.
- Content: `train_FD00x.txt`, `test_FD00x.txt`, `RUL_FD00x.txt` for four subsets, plus a readme
  and the paper. Space separated, no header, 26 columns: unit, cycle, 3 operating settings,
  21 sensors.

| subset | conditions | fault modes | train rows / engines | test rows / engines |
|---|---|---|---|---|
| FD001 | 1 | HPC | 20,631 / 100 | 13,096 / 100 |
| FD002 | 6 | HPC | 53,759 / 260 | 33,991 / 259 |
| FD003 | 1 | HPC, fan | 24,720 / 100 | 16,596 / 100 |
| FD004 | 6 | HPC, fan | 61,249 / 249 | 41,214 / 248 |

Total 265,256 rows. Known issues: the NASA readme says FD004 has 248 train and 249 test
engines; the files have 249 and 248 (the RUL file has 248 values). In FD001, setting_3 and
sensors 1, 5, 10, 16, 18 and 19 never change.

## FAA Service Difficulty Reports (the "what")

- Download page: https://www.faa.gov/av-info/download_SDR (one CSV per year, 1980-2026).
- Files used: `https://external.apic4e.faa.gov/sdrs/retrieve/SDR-2000.csv` ... `SDR-2025.csv`
  (26 files, 633 MB).
- Query portal: https://sdrs.faa.gov/ ; code tables (JASC, stage of operation, how discovered,
  nature of condition, precautionary procedure): https://sdrs.faa.gov/Documents/SDRS%20Look-Up%20Tables.zip ;
  JASC code document: https://sdrs.faa.gov/documents/JASC_Code.doc
- All 26 files share the same 76-column header; the last column, `Discrepancy`, is the free-text
  narrative.

Counts from the MapReduce statistics job (`reports/stats/mapreduce_stats.tsv`):

| | value |
|---|---|
| reports 2000-2025 | 1,503,619 |
| engine-related reports (JASC 7100-8099) | 70,520 (70,522 in the Spark table) |
| physical lines that are narrative continuations | 15,470 |
| `PartTotalTime` empty | 1,362,479 (91%) |
| `EngineMake` empty | 1,310,460 (87%) |

Known issues: narratives contain line breaks inside quoted fields, so line-based readers
(MapReduce) see continuation lines; Spark reads the files with `multiLine`. That is also why
MapReduce counts 70,520 engine reports and Spark 70,522. Part names are free text
(`BLADE`, `BLADES`, `FAN BLADE`). `HowDiscoveredCode` is mostly "Other"; `StageOfOperationCode`
is the useful field for when a problem was found.

## Not used

NASA N-CMAPSS (Arias Chao et al., 2021, https://www.mdpi.com/2306-5729/6/1/5) was in the
proposal. It is distributed as one 15.7 GB archive of all eight subsets
(`phm-datasets.s3.amazonaws.com/NASA/17. Turbofan Engine Degradation Simulation Data Set 2.zip`),
which did not fit the project timeline; it is listed as future work.
