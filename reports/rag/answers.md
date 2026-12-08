# Graph RAG answers (gemini-3.5-flash-lite)

## 1. What usually goes wrong with the compressor in real fleets, and what do crews do about it?

In real fleets, compressor issues primarily involve the compressor stalling or suffering damage. Top parts involved include the compressor, blades, and bearings [graph]. 

According to FAA reports and graph data, when a compressor stalls, crew actions include:
- Unscheduled landings [graph, DXTA2021122053920]
- Engine shutdowns [graph]
- Aborted takeoffs [graph, S9BA2015042700002]
- Other actions [graph, CA040830003]

For damaged blades, crews execute unscheduled landings [graph]. Additionally, compressors can experience foreign object damage (FOD) found during inspections [CA040728007, CA010809001], and compressor wheels can develop cracks [CA021122001].

## 2. How early do sensors warn before a compressor failure, and which sensor is most reliable?

Based on the provided NASA C-MAPSS simulation data, warning sensors provide median cycles of warning before failure ranging from 40 to 71 cycles, with 100.0% of engines warned across the listed configurations [graph]. 

Sensors with a 100.0% warning rate are considered equally reliable based on that metric in the evidence [graph]. The specific sensors and their performance are:
- Sensor 12 (phi fuel flow / Ps30 in FD003): 71 cycles, 100.0% [graph]
- Sensor 7 (P30 HPC outlet pressure in FD003): 54 cycles, 100.0% [graph]
- Sensor 11 (Ps30 HPC static pressure in FD003): 47 cycles, 100.0% [graph]
- Sensor 11 (Ps30 HPC static pressure in FD004): 45 cycles, 100.0% [graph]
- Sensor 12 (phi fuel flow / Ps30 in FD001): 40 cycles, 100.0% [graph]
- Sensor 11 (Ps30 HPC static pressure in FD001): 40 cycles, 100.0% [graph]

## 3. Which turbine parts fail most often and how are turbine problems usually found?

Based on the provided evidence, the top turbine parts by failure/issue count are TURBINE BLADES (347), BEARING (247), BLADE (241), TURBINE (204), and TURBINE WHEEL (168) [graph]. 

Turbine problems are most frequently found during inspections (1,078 occurrences), followed by in-flight events (661), unknown circumstances (273), and on the ground (60) [graph].

## 4. What happens when a fan blade is damaged?

Based on the provided evidence, when a fan blade is damaged, crew actions and findings include:
- Unscheduled landing (22 occurrences) or other actions (11 occurrences) [graph].
- Being discovered during inspections [ASMF200602001] or in flight [graph]. 
- Specific events such as a fan blade tip being found damaged and broken alongside a bent tip, leading to blade replacement [P5CA0401054], or transiting checks revealing multiple damaged blades where out-of-limit blades are replaced and others reworked [ASMF200602001].

## 5. The simulation shows compressor wear building up before failure. Which real compressor failures could condition monitoring catch earlier?

Based on the provided evidence, the FAA reports do not specifically discuss condition monitoring catching wear early before failure. However, the evidence notes that for high pressure compressor (HPC) blade failures caused by midspan shroud wear, IAE addressed the issue through a program to boresight high-time susceptible compressor blades [2005UALA00277]. 

Additionally, warning sensors from the NASA simulation can detect issues prior to failure with 100.0% reliability [graph]:
- **Sensor 12** (phi fuel flow / Ps30 in FD003 and FD001) warns at a median of 71 and 40 cycles before failure [graph].
- **Sensor 7** (P30 HPC outlet pressure in FD003) warns at a median of 54 cycles [graph].
- **Sensor 11** (Ps30 HPC static pressure in FD003, FD004, and FD001) warns at a median of 47, 45, and 40 cycles [graph].

