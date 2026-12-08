# Phase 10 - Graph RAG

## The question it answers

The bridging question needs both halves of the project at once: "the simulation shows
compressor wear before failure; what does that look like in real fleets?" No single table
answers it. The graph knows how sections, parts, conditions, crew actions and NASA warning
sensors connect; Elasticsearch holds the real narratives. Graph RAG (retrieval-augmented
generation) collects evidence from both and lets a language model write the answer from
that evidence only.

## How it works (`src/rag/graph_rag.py`)

1. **Sections.** Words in the question pick the engine sections (`compressor`, `stall`,
   `hpt` -> turbine ...). If none is named, all four gas path sections are used.
2. **Graph facts (Neo4j).** Per section: top parts (`HAS_PART`), the most common
   part -> condition -> crew action chains, how problems were found, and the NASA sensors
   that warn on that section with median lead cycles and % of engines warned (`WARNS`).
3. **Narratives (Elasticsearch).** The question is searched in `sdr_narratives`
   (narrative and part name, with the aviation synonyms), filtered to those sections.
4. **Graph hop.** For each retrieved report the graph adds what the crew did, what was
   observed and the engine model.
5. **Answer.** The evidence goes into one prompt that tells the model to use only that
   evidence and cite `[report_id]` or `[graph]`. Model: Gemini
   (`gemini-3.5-flash-lite`, free API key from Google AI Studio, temperature 0.2). If no
   key is set it tries a local Ollama model, and with no model at all it prints the
   evidence, so retrieval can be checked on its own.

## Run it

`GEMINI_API_KEY` and `NEO4J_PASSWORD` live in `docker/.env` (never committed). Neo4j and
Elasticsearch must be running (`--profile graph` and `--profile search`).

```powershell
$envs = Get-Content docker\.env | Where-Object { $_ -match '^(GEMINI_API_KEY|NEO4J_PASSWORD)=' } | ForEach-Object { "-e"; $_ }
docker exec @envs pm-spark-master python3 /opt/project/src/rag/graph_rag.py "What goes wrong with the compressor?"
docker exec @envs pm-spark-master python3 /opt/project/src/rag/evaluate.py
```

## Evaluation (`src/rag/evaluate.py`)

Five fixed questions (compressor failures and crew actions, sensor warning time, turbine
parts and how they are found, fan blade damage, and the bridging question). For each
answer two checks run without a human grader:

- **Citations:** every `[report_id]` in the answer must be one of the reports that were
  actually retrieved. An id that was not retrieved counts as invented.
- **Coverage:** the answer must mention the facts expected for that question
  (for example "stall" and "landing/shutdown" for the compressor question).

Results: `reports/rag/evaluation.tsv` (scores) and `reports/rag/answers.md` (full answers).
In the verification run all five questions were answered, no citation was invented, and
all expected facts were covered.

## Limits

- The automatic checks test citations and key facts, not every number. Reading the answers
  still matters: in one run the model gave sensor_11's lead time for the wrong NASA subset
  (47 cycles is FD003, not FD004). Numbers in the answers should be checked against
  `reports/insights/` before they are quoted.
- Section detection uses a keyword list, so a question that names no section falls back to
  all four gas path sections.
- The free Gemini tier has rate limits; the code waits and retries on 429/503. Free-tier
  prompts may be used by Google, which is acceptable here because the evidence is public
  NASA and FAA data.
- Earlier choice of a local Ollama model was dropped for the demo: it needed a 2 GB model
  download and more RAM than the laptop had free with the Docker stack running. The code
  still supports it (`OLLAMA_URL`, `OLLAMA_MODEL`).
