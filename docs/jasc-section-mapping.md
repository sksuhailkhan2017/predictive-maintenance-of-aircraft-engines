# JASC code to engine section

The FAA reports and the NASA data share no engine ids. They are joined through one
column, `engine_section`, that both tables carry. This file explains how FAA JASC codes
are mapped to it. Code: `add_engine_section()` in `src/transform/faa.py`.

## Scope

Only powerplant reports are kept: JASC codes 7100 to 8099 (chapters 71 to 80).
That gives 70,522 reports for 2000-2025.

## Rules (applied in order)

| Order | Rule | engine_section | Reports |
|---|---|---|---|
| 1 | code starts with 72 and part_name or part_location contains FAN | fan | 836 |
| 2 | code starts with 723 | compressor | 3,192 |
| 3 | code starts with 724 | combustor | 299 |
| 4 | code starts with 725 | turbine | 2,072 |
| 5 | code starts with 722 | inlet | 1,182 |
| 6 | any other code in 7100-8099 | other_engine | 62,941 |

## Checked against the FAA JASC table

Descriptions from `2026-07-09_JASC.xlsx` in the FAA SDRS look-up tables
(https://sdrs.faa.gov/Documents/SDRS%20Look-Up%20Tables.zip):

| Code | FAA description (shortened) | Our section |
|---|---|---|
| 7220 | the engine section through which air enters the compressor section (inlet case, inlet cone, guide vane) | inlet |
| 7230 | the engine section where incoming air is compressed (case, rotating portion of the compressor, fan blades, disc, bearing) | compressor |
| 7240 | the engine section in which fuel and air are mixed and burned (burner can, liner, vane ring) | combustor |
| 7250 | the engine section which contains the turbine disc and associated nozzles and cases | turbine |

## Why the FAN rule

The fan has no JASC code of its own. The FAA lists "fan blades" under 7230 (compressor),
and fan parts also show up under 7200 (engine general) and 7220 (inlet). Because the NASA
data has a separate fan fault mode, we need fan as its own section, so the part text decides.
The 836 fan reports come from 7220 (462), 7230 (286), 7200 (70), 7270 (9) and 7210 (3).
The most common part names are BLADE, FAN BLADE, SPACER, SHIM and FAN.

The rule only looks at chapter 72 (engine core). A word like FAN in other chapters,
for example a cooling fan in the fuel or oil system, stays `other_engine`.

## Limits

- Most reports (89%) are `other_engine`: fuel, ignition, bleed air, controls, indicating,
  exhaust, oil and starting. They are engine problems but not tied to one gas path section.
- Part names are free text and not always filled, so some fan reports filed under 7230
  without the word FAN are counted as compressor.

## Stage of operation to found_phase

From `2026-07-09_StageofOperation.xlsx`:

| found_phase | codes |
|---|---|
| inspection | IN (inspection/maintenance) |
| in_flight | TO, CL, CR, DE, AP, LD, HO (hovering), and the mission codes AA (air ambulance), AB (aerobatic), AG (agriculture), EX (external load), FF (fire fighting), MS (mapping/survey) |
| ground | TX (taxi/ground handling) |
| unknown | NR (not reported), UK (unknown), 00 (not available), empty |

The mission codes are not phases of flight, but they mean the aircraft was operating
on that mission, so they count as in_flight. They are about 300 reports in total.