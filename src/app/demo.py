"""Streamlit demo: ask the data (Graph RAG), search the FAA narratives, see the insights.

Start it with:  docker compose -f docker/docker-compose.yml --profile demo up -d demo
Open http://localhost:8501. Pages can be opened directly, e.g. ?page=ask&q=...
"""
import os
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.rag.graph_rag import MODEL_NAME, NEO4J_URI, answer  # noqa: E402
from src.search.es import search  # noqa: E402

INSIGHTS = ROOT / "reports" / "insights"
STATS = ROOT / "reports" / "stats" / "mapreduce_stats.tsv"
PAGES = {"ask": "Ask the data", "search": "Search reports", "insights": "Insights", "pipeline": "Pipeline"}
EXAMPLES = [
    "What usually goes wrong with the compressor in real fleets, and what do crews do about it?",
    "The simulation shows compressor wear building up before failure. Which real compressor "
    "failures could condition monitoring catch earlier?",
    "What happens when a fan blade is damaged?",
    "Which turbine parts fail most often and how are turbine problems usually found?",
]
SECTIONS = ["fan", "compressor", "combustor", "turbine", "inlet", "other_engine"]

st.set_page_config(page_title="Engine Maintenance Demo", layout="wide")


@st.cache_resource
def neo4j_driver():
    from neo4j import GraphDatabase
    return GraphDatabase.driver(NEO4J_URI, auth=("neo4j", os.environ["NEO4J_PASSWORD"]))


@st.cache_data
def read_tsv(name):
    return pd.read_csv(INSIGHTS / name, sep="\t")


@st.cache_data(show_spinner=False)
def run_rag(question):
    with neo4j_driver().session(database="neo4j") as session:
        result = answer(question, session)
    result.pop("prompt")
    return result


# ---- navigation (also settable from the URL so a page can be linked or captured)
params = st.query_params
keys = list(PAGES)
start = keys.index(params.get("page")) if params.get("page") in keys else 0
st.sidebar.title("Predictive Maintenance of Aircraft Engines")
st.sidebar.caption("DS8003 Group 9")
page = st.sidebar.radio("Page", keys, index=start, format_func=PAGES.get)
st.sidebar.markdown(
    "**Stack**  \nHDFS + MapReduce · Spark + Iceberg · Spark SQL · Elasticsearch · Neo4j · "
    f"Graph RAG ({MODEL_NAME})"
)


def page_ask():
    st.header("Ask the data")
    st.caption("Graph RAG: facts from the Neo4j graph + matching FAA narratives from Elasticsearch, "
               "answered by an LLM that may only use that evidence and must cite it.")
    preset = params.get("q", "")
    choice = st.selectbox("Example questions", [""] + EXAMPLES,
                          index=(EXAMPLES.index(preset) + 1) if preset in EXAMPLES else 0)
    question = st.text_input("Your question", value=preset or choice)
    if not (st.button("Ask", type="primary") or preset) or not question:
        return
    with st.spinner("Retrieving evidence and asking the model..."):
        result = run_rag(question)

    st.subheader("Answer")
    st.markdown(result["answer"] or "_No model answer (check GEMINI_API_KEY); evidence below._")
    c1, c2, c3 = st.columns(3)
    c1.metric("Sections", ", ".join(result["sections"]))
    c2.metric("FAA reports retrieved", len(result["reports"]))
    c3.metric("Model", MODEL_NAME)

    st.subheader("Evidence from the graph")
    for section, facts in result["facts"].items():
        left, right = st.columns(2)
        left.markdown(f"**{section}: part → condition → crew action**")
        left.dataframe(pd.DataFrame(facts["chains"]), hide_index=True, use_container_width=True)
        right.markdown(f"**{section}: NASA sensors that warn (simulation)**")
        sensors = pd.DataFrame(facts["warning_sensors"])
        if sensors.empty:
            right.write("No NASA fault mode for this section.")
        else:
            right.dataframe(sensors, hide_index=True, use_container_width=True)

    st.subheader("Retrieved FAA reports (Elasticsearch)")
    cols = ["report_id", "engine_section", "part_name", "part_condition", "found_phase", "action", "narrative"]
    st.dataframe(pd.DataFrame(result["reports"])[cols], hide_index=True, use_container_width=True)


def page_search():
    st.header("Search the FAA narratives")
    st.caption("Elasticsearch index sdr_narratives: 70,522 engine reports, aviation synonyms "
               "(HPT = high pressure turbine ...) and typo tolerance.")
    query = st.text_input("Search text", value=params.get("q", "compressor stall"))
    picked = st.multiselect("Engine sections", SECTIONS, default=[])
    fuzzy = st.checkbox("Allow typos (fuzzy)", value=params.get("fuzzy") == "1")
    match = {"multi_match": {"query": query, "fields": ["narrative", "part_name^2"], "operator": "and"}}
    if fuzzy:
        match["multi_match"]["fuzziness"] = "AUTO"
    body = {"track_total_hits": True, "size": 10,
            "query": {"bool": {"must": match, "filter": [{"terms": {"engine_section": picked}}] if picked else []}},
            "aggs": {"phase": {"terms": {"field": "found_phase"}},
                     "section": {"terms": {"field": "engine_section"}}}}
    result = search(body)
    st.metric("Matching reports", f"{result['hits']['total']['value']:,}")
    left, right = st.columns(2)
    for col, name, title in [(left, "phase", "When was it found?"), (right, "section", "Engine section")]:
        buckets = result["aggregations"][name]["buckets"]
        col.markdown(f"**{title}**")
        if buckets:
            col.bar_chart(pd.DataFrame(buckets).set_index("key")["doc_count"])
    rows = [{k: h["_source"].get(k) for k in ["report_id", "report_year", "engine_section", "part_name",
                                                "part_condition", "found_phase", "narrative"]}
            for h in result["hits"]["hits"]]
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


def page_insights():
    st.header("Five insights")
    lead = read_tsv("01_sensor_lead_time.tsv")
    found = read_tsv("05_how_found.tsv")
    bridge = read_tsv("06_bridge.tsv")
    fd1 = lead[lead.subset == "FD001"].set_index("sensor")
    c1, c2, c3 = st.columns(3)
    c1.metric("Warning from sensor_11 (Ps30)", f"{int(fd1.loc['sensor_11', 'median_lead_cycles'])} cycles",
              "100% of engines warned")
    comp = found.set_index("engine_section").loc["compressor"]
    c2.metric("Compressor problems found in flight", f"{comp['pct_in_flight_known']}%", "of reports with a known phase")
    c3.metric("FAA engine reports analysed", "70,522", "2000-2025")

    st.subheader("1. When: cycles of warning before failure (FD001)")
    chart = (alt.Chart(fd1.reset_index())
             .mark_bar()
             .encode(x=alt.X("median_lead_cycles:Q", title="median cycles of warning before failure"),
                     y=alt.Y("sensor_name:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260)),
                     color=alt.Color("pct_engines_alarmed:Q", title="% engines warned",
                                     scale=alt.Scale(scheme="blues", domain=[60, 100])),
                     tooltip=["sensor", "sensor_name", "median_lead_cycles", "pct_engines_alarmed"])
             .properties(height=380))
    st.altair_chart(chart, use_container_width=True)
    st.caption("Darker = warns on more engines. sensor_9 and sensor_14 warn earliest but only on 66-78% of "
               "engines; sensor_11 (Ps30) warns on all of them, about 40 cycles ahead.")

    st.subheader("2. What: how problems are found, per section")
    st.bar_chart(found.set_index("engine_section")[["pct_inspection", "pct_in_flight", "pct_ground", "pct_unknown"]])

    left, right = st.columns(2)
    left.subheader("3. What fails")
    left.dataframe(read_tsv("03_what_fails.tsv"), hide_index=True, use_container_width=True)
    right.subheader("4. Service age (part hours)")
    right.dataframe(read_tsv("04_service_age.tsv"), hide_index=True, use_container_width=True)

    st.subheader("5. The bridge: simulation warning time next to real-fleet behaviour")
    st.dataframe(bridge, hide_index=True, use_container_width=True)


def page_pipeline():
    st.header("Pipeline")
    st.code("FAA SDR CSVs + NASA C-MAPSS  ->  HDFS /raw  ->  MapReduce (dataset statistics)\n"
            "                              ->  Spark  ->  Iceberg: engine_cycles, sdr_reports\n"
            "                              ->  Spark SQL insights | Elasticsearch | Neo4j  ->  Graph RAG",
            language=None)
    stats = pd.read_csv(STATS, sep="\t", header=None, names=["key", "value"], encoding="utf-8-sig")
    parts = stats["key"].str.split("|", expand=True)
    stats["stat"], stats["group"] = parts[1], parts[2]
    per_year = stats[stats.stat == "sdr_reports_per_year"].set_index("group")["value"].rename("all reports")
    engine = stats[stats.stat == "sdr_engine_reports_per_year"].set_index("group")["value"].rename("engine reports")
    c1, c2, c3 = st.columns(3)
    c1.metric("FAA reports 2000-2025", f"{per_year.sum():,}")
    c2.metric("Engine reports", f"{engine.sum():,}")
    nasa = stats[stats.stat == "cmapss_rows"]["value"].sum()
    c3.metric("NASA C-MAPSS rows", f"{nasa:,}")
    left, right = st.columns(2)
    left.subheader("All FAA reports per year")
    left.line_chart(per_year)
    right.subheader("Engine reports per year")
    right.line_chart(engine)
    st.caption("Counted by the MapReduce statistics job over the raw files in HDFS. "
               "The Spark table has 70,522 engine reports: Spark's multi-line CSV reader recovers two "
               "reports whose narrative line breaks the line-by-line MapReduce reader skips.")


{"ask": page_ask, "search": page_search, "insights": page_insights, "pipeline": page_pipeline}[page]()
