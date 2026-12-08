"""Graph RAG: answer a question from the Neo4j graph and the Elasticsearch narratives.

1. find the engine sections the question is about
2. graph facts: top parts, part -> condition -> action chains, warning sensors
3. matching FAA narratives from Elasticsearch, enriched with graph links
4. an LLM writes the answer from that evidence only, citing report ids:
   Gemini (free API key from Google AI Studio) when GEMINI_API_KEY is set,
   otherwise a local Ollama model if one is running

Run inside pm-spark-master (no Spark needed):
  python3 /opt/project/src/rag/graph_rag.py "What goes wrong with the compressor?"
Needs NEO4J_PASSWORD. Without a reachable LLM it prints the evidence only.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.search.es import search  # noqa: E402

NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://neo4j:7687")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://host.docker.internal:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
MODEL_NAME = GEMINI_MODEL if GEMINI_KEY else OLLAMA_MODEL
GAS_PATH = ["fan", "compressor", "combustor", "turbine"]

# words in a question that point to a section (checked on lower case words)
SECTION_WORDS = {
    "fan": ["fan", "fans"],
    "compressor": ["compressor", "compressors", "hpc", "lpc", "stall", "stalls", "surge"],
    "combustor": ["combustor", "combustion", "liner", "burner"],
    "turbine": ["turbine", "turbines", "hpt", "lpt", "egt"],
    "inlet": ["inlet", "spinner"],
}


def find_sections(question):
    """Sections named in the question; all four gas path sections if none."""
    words = set(re.findall(r"[a-z]+", question.lower()))
    found = [s for s, keys in SECTION_WORDS.items() if words & set(keys)]
    return found or list(GAS_PATH)


GRAPH_PARTS = """
MATCH (s:Section {name: $section})-[h:HAS_PART]->(p:Part)
RETURN p.name AS part, h.reports AS reports ORDER BY reports DESC LIMIT 5
"""
GRAPH_CHAINS = """
MATCH (s:Section {name: $section})<-[:IN_SECTION]-(r:Report)-[:ABOUT_PART]->(p:Part),
      (r)-[:PART_WAS]->(c:Condition), (r)-[:LED_TO]->(a:Action)
WHERE a.code <> 'K' AND a.code <> '0'
RETURN p.name AS part, c.name AS condition, a.description AS action, count(*) AS reports
ORDER BY reports DESC LIMIT 5
"""
GRAPH_PHASES = """
MATCH (s:Section {name: $section})<-[:IN_SECTION]-(r:Report)
RETURN r.found_phase AS phase, count(*) AS reports ORDER BY reports DESC
"""
GRAPH_SENSORS = """
MATCH (n:Sensor)-[w:WARNS]->(s:Section {name: $section})
RETURN n.name AS sensor, n.label AS label, w.subset AS subset,
       w.median_lead_cycles AS lead_cycles, w.pct_engines_alarmed AS pct_alarmed
ORDER BY pct_alarmed DESC, lead_cycles DESC LIMIT 6
"""
GRAPH_REPORTS = """
UNWIND $ids AS id
MATCH (r:Report {id: id})
OPTIONAL MATCH (r)-[:LED_TO]->(a:Action)
OPTIONAL MATCH (r)-[:SHOWED]->(n:Nature)
OPTIONAL MATCH (r)-[:ON_ENGINE]->(e:EngineModel)
RETURN r.id AS id, a.description AS action, n.description AS nature, e.name AS engine
"""


def graph_facts(session, sections):
    facts = {}
    for section in sections:
        facts[section] = {
            "top_parts": [dict(r) for r in session.run(GRAPH_PARTS, section=section)],
            "chains": [dict(r) for r in session.run(GRAPH_CHAINS, section=section)],
            "found_phase": [dict(r) for r in session.run(GRAPH_PHASES, section=section)],
            "warning_sensors": [dict(r) for r in session.run(GRAPH_SENSORS, section=section)],
        }
    return facts


def narratives(question, sections, size=6):
    body = {
        "size": size,
        "query": {"bool": {
            "must": {"multi_match": {"query": question, "fields": ["narrative", "part_name^2"]}},
            "filter": {"terms": {"engine_section": sections}},
        }},
        "_source": ["report_id", "engine_section", "part_name", "part_condition", "found_phase", "narrative"],
    }
    docs = []
    for hit in search(body)["hits"]["hits"]:
        src = hit["_source"]
        src["narrative"] = " ".join((src.get("narrative") or "").split())[:400]
        docs.append(src)
    return docs


def add_graph_links(session, docs):
    """Hop from each retrieved report back into the graph: action, nature, engine."""
    links = {r["id"]: dict(r) for r in session.run(GRAPH_REPORTS, ids=[d["report_id"] for d in docs])}
    for doc in docs:
        link = links.get(doc["report_id"], {})
        doc["action"], doc["nature"], doc["engine"] = link.get("action"), link.get("nature"), link.get("engine")
    return docs


def build_prompt(question, facts, docs):
    lines = ["You answer questions about aircraft engine maintenance for a student project.",
             "Use ONLY the evidence below. If the evidence does not answer the question, say so.",
             "Cite FAA reports as [report_id] and graph facts as [graph]. Keep it under 200 words.", "",
             "GRAPH FACTS (counts are FAA reports 2000-2025; sensors are from the NASA C-MAPSS simulation):"]
    for section, f in facts.items():
        lines.append(f"- section {section}:")
        lines.append("  top parts: " + ", ".join(f"{p['part']} ({p['reports']})" for p in f["top_parts"]))
        lines.append("  part -> condition -> crew action: " + "; ".join(
            f"{c['part']} -> {c['condition']} -> {c['action']} ({c['reports']})" for c in f["chains"]))
        lines.append("  found during: " + ", ".join(f"{p['phase']} {p['reports']}" for p in f["found_phase"]))
        if f["warning_sensors"]:
            lines.append("  warning sensors (median cycles of warning before failure, % of engines warned; "
                         "a higher % means a more reliable sensor): " + "; ".join(
                f"{s['sensor']} {s['label']} in {s['subset']}: {s['lead_cycles']} cycles, {s['pct_alarmed']}%"
                for s in f["warning_sensors"]))
    lines += ["", "FAA REPORTS:"]
    for d in docs:
        lines.append(f"[{d['report_id']}] section={d['engine_section']} part={d.get('part_name')} "
                     f"condition={d.get('part_condition')} found={d.get('found_phase')} action={d.get('action')} "
                     f"engine={d.get('engine')}: {d['narrative']}")
    lines += ["", f"QUESTION: {question}", "ANSWER:"]
    return "\n".join(lines)


def _post_json(url, payload, headers, timeout):
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                 headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def generate_gemini(prompt, tries=4):
    payload = {"contents": [{"parts": [{"text": prompt}]}],
               "generationConfig": {"temperature": 0.2, "maxOutputTokens": 800}}
    for attempt in range(tries):
        try:
            # key goes in a header, not the URL, so it never shows up in logs
            result = _post_json(GEMINI_URL.format(model=GEMINI_MODEL), payload,
                                {"x-goog-api-key": GEMINI_KEY}, timeout=120)
            parts = result["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts).strip()
        except urllib.error.HTTPError as err:
            # free tier: 429 = rate limit, 500/503 = busy; wait and try again
            if err.code not in (429, 500, 503) or attempt == tries - 1:
                raise
            time.sleep(10 * (attempt + 1))


def generate_ollama(prompt):
    payload = {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False,
               "options": {"temperature": 0.2, "num_predict": 400}}
    return _post_json(f"{OLLAMA_URL}/api/generate", payload, {}, timeout=300)["response"].strip()


def generate(prompt):
    """Gemini if a key is set, else Ollama. Returns None if no model answers."""
    name, fn = ("Gemini", generate_gemini) if GEMINI_KEY else ("Ollama", generate_ollama)
    try:
        return fn(prompt)
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")[:300]
        print(f"({name} returned {err.code}: {detail})", file=sys.stderr)
    except (urllib.error.URLError, TimeoutError, ConnectionError, KeyError, IndexError) as err:
        print(f"({name} not usable: {err})", file=sys.stderr)
    return None


def answer(question, session):
    sections = find_sections(question)
    facts = graph_facts(session, sections)
    docs = add_graph_links(session, narratives(question, sections))
    prompt = build_prompt(question, facts, docs)
    return {"question": question, "sections": sections, "facts": facts, "reports": docs,
            "prompt": prompt, "answer": generate(prompt)}


def main():
    from neo4j import GraphDatabase

    question = " ".join(sys.argv[1:]) or "What goes wrong with the compressor and what do crews do about it?"
    with GraphDatabase.driver(NEO4J_URI, auth=("neo4j", os.environ["NEO4J_PASSWORD"])) as driver:
        with driver.session(database="neo4j") as session:
            result = answer(question, session)
    print(result["prompt"] if result["answer"] is None else result["answer"])


if __name__ == "__main__":
    main()
