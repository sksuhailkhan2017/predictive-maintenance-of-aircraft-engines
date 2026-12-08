"""Draw the report and slide figures from the saved insight results.

Reads reports/insights/*.tsv and reports/stats/mapreduce_stats.tsv, writes PNGs to
reports/figures/. No Spark needed:
  docker exec pm-spark-master python3 /opt/project/src/analytics/make_figures.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
INSIGHTS = ROOT / "reports" / "insights"
OUT = ROOT / "reports" / "figures"
NAVY, AMBER, GREY, RED, SKY = "#14213D", "#FCA311", "#9AA5B8", "#C8553D", "#7FA7D9"

plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titleweight": "bold", "axes.titlesize": 13, "figure.dpi": 150})


def tsv(name):
    return pd.read_csv(INSIGHTS / name, sep="\t")


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, bbox_inches="tight")
    plt.close(fig)
    print("wrote", OUT / name)


def sensor_lead_time():
    df = tsv("01_sensor_lead_time.tsv")
    df = df[df.subset == "FD001"].sort_values("median_lead_cycles")
    colors = [NAVY if p == 100 else (SKY if p >= 90 else GREY) for p in df.pct_engines_alarmed]
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.barh(df.sensor + "  " + df.sensor_name, df.median_lead_cycles, color=colors)
    for bar, pct in zip(bars, df.pct_engines_alarmed):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2, f"{pct:.0f}% of engines",
                va="center", fontsize=9, color="#444")
    ax.set_xlabel("median cycles of warning before failure")
    ax.set_title("When: how early each sensor warns (FD001, 100 engines)")
    ax.set_xlim(0, df.median_lead_cycles.max() * 1.35)
    save(fig, "01_sensor_lead_time.png")


def regime_normalisation():
    df = tsv("02_regime_normalisation.tsv")
    df = df[df.subset == "FD002"].pivot(index="sensor", columns="method", values="pct_engines_alarmed")
    df = df.sort_values("normalised")
    fig, ax = plt.subplots(figsize=(8, 5))
    y = range(len(df))
    ax.barh([i + 0.2 for i in y], df["normalised"], height=0.4, color=NAVY, label="normalised per regime")
    ax.barh([i - 0.2 for i in y], df["raw"], height=0.4, color=AMBER, label="raw sensor value")
    ax.set_yticks(list(y), df.index)
    ax.set_xlabel("% of engines where the sensor gives a warning")
    ax.set_title("Six flight conditions hide the wear until each regime is normalised (FD002)")
    ax.legend(loc="lower right")
    save(fig, "02_regime_normalisation.png")


def what_fails():
    df = tsv("03_what_fails.tsv")
    sections = ["compressor", "turbine", "fan", "combustor"]
    fig, axes = plt.subplots(2, 2, figsize=(10, 6))
    for ax, section in zip(axes.flat, sections):
        part = df[df.engine_section == section].sort_values("reports")
        ax.barh(part.part_name + " (" + part.top_condition.str.lower() + ")", part.reports, color=NAVY)
        ax.set_title(section)
        ax.tick_params(axis="y", labelsize=9)
    fig.suptitle("What fails in real fleets: top parts per section (FAA 2000-2025, most common condition)",
                 fontweight="bold")
    save(fig, "03_what_fails.png")


def how_found():
    df = tsv("05_how_found.tsv").set_index("engine_section")
    df = df.loc[["inlet", "fan", "combustor", "turbine", "other_engine", "compressor"]]
    parts = [("pct_inspection", "found at inspection", SKY), ("pct_in_flight", "found in flight", RED),
             ("pct_ground", "on the ground", GREY), ("pct_unknown", "unknown", "#DDDDDD")]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    left = [0] * len(df)
    for col, label, color in parts:
        ax.barh(df.index, df[col], left=left, color=color, label=label)
        left = [a + b for a, b in zip(left, df[col])]
    for i, v in enumerate(df.pct_in_flight):
        ax.text(df.pct_inspection.iloc[i] + v / 2, i, f"{v:.0f}%", va="center", ha="center", color="white",
                fontweight="bold", fontsize=9)
    ax.set_xlabel("% of FAA engine reports")
    ax.set_title("Caught in flight or at inspection? Compressor problems most often appear in flight")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.38), ncol=4, frameon=False)
    save(fig, "05_how_found.png")


def service_age():
    df = tsv("04_service_age.tsv")
    df = df[df.engine_section != "other_engine"].sort_values("median_part_hours")
    fig, ax = plt.subplots(figsize=(8, 4))
    err = [df.median_part_hours - df.p25_part_hours, df.p75_part_hours - df.median_part_hours]
    ax.barh(df.engine_section, df.median_part_hours, xerr=err, color=NAVY, ecolor=GREY, capsize=4)
    for i, (h, n) in enumerate(zip(df.median_part_hours, df.reports_with_hours)):
        ax.text(150, i, f"{h:,.0f} h  (n={n})", va="center", color="white", fontsize=9)
    ax.set_xlabel("hours on the part when the report was filed (median, bars = middle 50%)")
    ax.set_title("At what age do parts fail? Turbine parts fail youngest")
    save(fig, "04_service_age.png")


def reports_per_year():
    stats = pd.read_csv(ROOT / "reports" / "stats" / "mapreduce_stats.tsv", sep="\t",
                        header=None, names=["key", "value"], encoding="utf-8-sig")
    parts = stats.key.str.split("|", expand=True)
    stats["stat"], stats["group"] = parts[1], parts[2]
    total = stats[stats.stat == "sdr_reports_per_year"].set_index("group").value
    engine = stats[stats.stat == "sdr_engine_reports_per_year"].set_index("group").value
    fig, ax1 = plt.subplots(figsize=(9, 4))
    ax1.plot(total.index, total.values, color=GREY, label="all reports")
    ax1.set_ylabel("all reports per year")
    ax2 = ax1.twinx()
    ax2.plot(engine.index, engine.values, color=NAVY, linewidth=2, label="engine reports")
    ax2.set_ylabel("engine reports per year", color=NAVY)
    ax2.spines["right"].set_visible(True)
    ax1.set_xticks(total.index[::5])
    ax1.set_title(f"FAA reports per year: {total.sum():,} in total, {engine.sum():,} about engines (MapReduce)")
    save(fig, "00_reports_per_year.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    reports_per_year()
    sensor_lead_time()
    regime_normalisation()
    what_fails()
    service_age()
    how_found()


if __name__ == "__main__":
    main()
