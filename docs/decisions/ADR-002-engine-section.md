# ADR-002: engine_section as the shared vocabulary

Status: accepted

## Context

The NASA C-MAPSS data (when an engine degrades) and the FAA Service Difficulty Reports
(what fails in real fleets) share no engine ids, models or dates. To answer the bridging
question we need a column with the same meaning in both tables.

## Decision

Both tables carry `engine_section`, using the gas path sections of a turbofan:
`fan`, `compressor`, `combustor`, `turbine`, plus `inlet` and `other_engine` on the FAA side.

NASA (`engine_cycles`):

| subset | fault modes | engine_section |
|---|---|---|
| FD001, FD002 | HPC degradation | compressor |
| FD003, FD004 | HPC and fan degradation | compressor_or_fan |

FAA (`sdr_reports`): mapped from the JASC code, see `docs/jasc-section-mapping.md`.

## Why compressor_or_fan

FD003 and FD004 contain two fault modes, but the files do not say which engine has which.
Guessing a per-engine label (for example by clustering sensor trends) would add a made-up
column that later queries would treat as fact. So these engines get `compressor_or_fan`,
and queries that join to the FAA side can match it to both `compressor` and `fan`.

## Why the FAN text rule

The FAA has no JASC code for the fan; fan blades are filed under 7230 (compressor) and
fan parts also appear under 7200 and 7220. Since NASA models a fan fault separately, we
split fan out of chapter 72 when the part name or location contains FAN.

## Consequences

- Joins between the tables are on section level, not on engine level. The bridge says
  "this kind of section fails this often in real fleets", not "this engine will fail".
- `other_engine` (89% of FAA reports) has no NASA counterpart and is left out of the bridge.
- Changing the vocabulary means updating both transforms, the tests and Suhail's queries.