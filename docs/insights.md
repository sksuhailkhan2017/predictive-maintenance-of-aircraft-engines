# Insights

Queries: `sql/insights/01..06_*.sql`, run by `src/analytics/run_insights.py` (each result is
saved as an Iceberg table `lakehouse.pm.insight_*` and as a TSV in `reports/insights/`).
Figures: `src/analytics/make_figures.py` -> `reports/figures/`.

## 1. When: how early does each sensor warn? (Spark SQL on engine_cycles)

Method (FD001 and FD003 train engines, run to failure): per engine and sensor, baseline = mean
and standard deviation of the first 30 cycles; 10-cycle rolling mean; alarm = first cycle after
30 where the smoothed value is more than 3 standard deviations from the baseline;
lead = failure cycle - alarm cycle.

| sensor (FD001) | median cycles of warning | % of engines that alarm |
|---|---:|---:|
| sensor_9 Nc core speed | 65 | 66 |
| sensor_14 NRc corrected core speed | 57 | 78 |
| **sensor_11 Ps30 HPC static pressure** | **40** | **100** |
| sensor_12 phi fuel flow / Ps30 | 40 | 100 |
| sensor_7 P30 HPC outlet pressure | 36 | 100 |
| sensor_4 T50 LPT outlet temp | 35 | 100 |

Finding: the earliest sensors are unreliable (they miss up to a third of engines); sensor_11
warns on every engine about 40 cycles before failure (FD003: 47 cycles, also 100%).
Figure: `reports/figures/01_sensor_lead_time.png`.

## 2. When, under real flight conditions: normalise per regime (FD002, FD004)

The same alarm rule on raw sensor values warns on 0% of engines, because the six flight
conditions move the sensors far more than wear does. Normalising each sensor by its regime's
mean and standard deviation brings sensor_11 to 100% of engines (FD002 median 39 cycles,
FD004 45). Figure: `reports/figures/02_regime_normalisation.png`.

## 3. What fails in real fleets (Spark SQL on sdr_reports)

Top parts per section with their most common condition:

| section | top parts |
|---|---|
| compressor | COMPRESSOR 859 (stalled), BLADE 673 (damaged), BLADES 148, ENGINE 135 (stalled), BEARING 85 (failed) |
| turbine | TURBINE BLADES 347 (damaged), BEARING 247 (spalled), BLADE 241, TURBINE 204, TURBINE WHEEL 168 |
| fan | BLADE 209 (damaged), FAN BLADE 188, SPACER 74 (debonded), SHIM 70 (worn), FAN 61 (out of balance) |
| combustor | COMBUSTION LINER 49 (cracked), COMBUST CHAMBER 40, COMBUSTION CASE 26, CASE 24, LINER 17 |

Figure: `reports/figures/03_what_fails.png`.

## 4. At what service age (part hours)

| section | reports with part hours | median part hours | middle 50% |
|---|---:|---:|---|
| turbine | 948 of 2,072 | 3,129 | 1,007 - 18,010 |
| combustor | 105 of 299 | 4,180 | 1,486 - 15,155 |
| compressor | 952 of 3,192 | 8,976 | 2,069 - 29,832 |
| fan | 152 of 836 | 19,321 | 5,930 - 31,519 |
| inlet | 130 of 1,182 | 30,271 | 15,711 - 42,341 |

Turbine parts fail youngest. Values outside 1-150,000 hours are treated as typos. Only about
30% of reports record part hours, so these are indications, not fleet statistics.
Figure: `reports/figures/04_service_age.png`.

## 5. Caught in flight or at inspection?

| section | at inspection | in flight | in flight, of reports with a known phase |
|---|---:|---:|---:|
| compressor | 39.2% | 48.9% | **54.0%** |
| turbine | 52.0% | 31.9% | 36.7% |
| fan | 65.2% | 25.4% | 27.7% |
| combustor | 62.5% | 19.7% | 23.0% |
| inlet | 82.7% | 11.2% | 11.7% |

Compressor problems are the ones most often discovered by the crew in flight; inlet and fan
damage is mostly found at inspection. Figure: `reports/figures/05_how_found.png`.
Elasticsearch confirms it from the text: 1,369 of the 1,525 narratives that say "compressor
stall" were found in flight.

## Bridge: joining the two halves (insight 6, Neo4j, Graph RAG)

`sql/insights/06_bridge.sql` joins on `engine_section`:

| section | NASA subsets | sensor_11 warning (median cycles) | FAA reports | in flight (known phase) |
|---|---|---|---:|---:|
| compressor | FD001-FD004 | 39-47 | 3,192 | 54.0% |
| fan | FD003, FD004 | 45-47 | 836 | 27.7% |

The compressor wears visibly about 40 cycles before failure in the simulation, yet in real
fleets more than half of compressor problems surface in flight, most often as a stall. The
Neo4j graph adds what happens next: COMPRESSOR -> STALLED -> unscheduled landing (197 reports),
engine shutdown (86), aborted takeoff (82). Condition monitoring on compressor pressure
(sensor_11) is the case for maintenance by condition rather than by calendar.
