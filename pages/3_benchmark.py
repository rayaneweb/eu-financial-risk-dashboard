"""Page 3 — Comparison (étape 5) : mieux ou moins bien que quoi ?"""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard import (
    AMBER, BENCH, CRITICAL, CYAN, PINK, country_name, load_data, question, section, style, values,
)
from src.indicators import BY_KEY, EURO_AREA, INDICATORS, REGIONS

df = load_data()
f = st.session_state["filters"]
year, members, focus, key = f["year"], f["members"], f["focus"], f["indicator"]
name = country_name(focus)

section(f"5 · Comparison — {name} vs the EU in {year}", "Better or worse compared with what?")


def reading(ind, actual, benchmark) -> str:
    """Lecture métier de l'écart, selon le sens de l'indicateur."""
    if ind.threshold and actual > ind.threshold:
        return "Above alert threshold"
    if ind.direction == 0:
        return "Higher than EU" if actual > benchmark else "Lower than EU"
    riskier = actual > benchmark if ind.direction == 1 else actual < benchmark
    return "Riskier than EU" if riskier else "Safer than EU"


# ── Actual | Benchmark | Difference | Percentage change ─────────────────────
question(f"How does {name} compare with the EU median and the official alert thresholds?")
rows = []
for ind in INDICATORS:
    all_countries = values(df, ind.key, year)
    if focus not in all_countries:
        continue
    actual, benchmark = all_countries[focus], all_countries.median()
    rows.append({
        "Indicator": ind.label,
        "Actual": actual,
        "Benchmark (EU-27 median)": benchmark,
        "Difference": actual - benchmark,
        "Percentage change": (actual - benchmark) / abs(benchmark) * 100,
        "Alert threshold": f"{ind.threshold:g}%" if ind.threshold else "—",  # tiret si pas de seuil
        "Reading": reading(ind, actual, benchmark),
    })
table = pd.DataFrame(rows)
st.dataframe(
    table, hide_index=True, alt=f"Benchmark table for {name}",
    column_config={
        "Actual": st.column_config.NumberColumn(format="%.1f%%"),
        "Benchmark (EU-27 median)": st.column_config.NumberColumn(format="%.1f%%"),
        "Difference": st.column_config.NumberColumn(format="%+.1f pp"),
        "Percentage change": st.column_config.NumberColumn(format="%+.0f%%"),
    },
)
st.download_button("Download this benchmark (CSV)", table.to_csv(index=False).encode("utf-8"),
                   file_name=f"benchmark_{focus}_{year}.csv", icon=":material/download:")
st.caption("Difference in percentage points (pp). Percentage change = difference / benchmark.")

# ── Position parmi les 27 ───────────────────────────────────────────────────
question(f"On which risks is {name} riskier than most EU countries?")
positions = []
for ind in INDICATORS:
    if ind.direction == 0:
        continue  # indicateurs descriptifs : ni bons ni mauvais
    all_countries = values(df, ind.key, year)
    percentile = (all_countries * ind.direction).rank(pct=True)[focus] * 100  # 100 = le plus risqué
    positions.append({"Indicator": ind.label, "Risk percentile": percentile,
                      "Position": "Riskier than the median" if percentile > 50 else "Safer than the median"})
fig = px.bar(pd.DataFrame(positions), x="Risk percentile", y="Indicator", orientation="h", color="Position",
             color_discrete_map={"Riskier than the median": PINK, "Safer than the median": CYAN},
             range_x=[0, 100], labels={"Indicator": ""})
fig.add_vline(x=50, line_dash="dash", line_color=BENCH, annotation_text="EU median")
st.plotly_chart(style(fig, height=320), alt=f"Risk percentile of {name}")
st.caption("0 = safest country of the EU, 100 = riskiest. Household net worth is reversed (low = risky).")

# ── Segmentation : structure du système financier ───────────────────────────
question("Is each financial system bank-based or market-based? (risk outside banks is less supervised)")
parts = {"bank_share": "Banks & central bank", "insurance_share": "Insurers & pension funds",
         "nonbank_share": "Investment funds & other intermediaries"}
structure = df[(df["year"] == year) & df["geo"].isin(members) & df["indicator"].isin(parts)].copy()
structure["Holder"] = structure["indicator"].map(parts)
order = structure[structure["indicator"] == "bank_share"].sort_values("value")["country"]
fig = px.bar(structure, x="value", y="country", color="Holder", orientation="h",
             category_orders={"country": list(order), "Holder": list(parts.values())},
             color_discrete_sequence=[CYAN, AMBER, PINK],
             labels={"value": "% of financial sector assets", "country": ""})
st.plotly_chart(style(fig, height=max(350, 22 * len(order) + 100)), alt="Structure of financial sector assets")

# ── Segmentation : régions / zone euro ──────────────────────────────────────
ind = BY_KEY[key]
question(f"{ind.label}: is it concentrated in one part of the EU?")
segment_by = st.segmented_control("Segment by", ["Region", "Euro area membership"], default="Region", key="seg_by")
data = df[(df["indicator"] == key) & (~df["is_aggregate"])].copy()
if segment_by == "Euro area membership":
    data["segment"] = data["geo"].isin(EURO_AREA).map({True: "Euro area", False: "Non-euro area"})
else:
    data["segment"] = data["geo"].map(REGIONS)
medians = data.groupby(["segment", "year"], as_index=False)["value"].median()
if segment_by == "Region":
    fig = px.line(medians, x="year", y="value", facet_col="segment", color_discrete_sequence=[CYAN],
                  labels={"value": ind.unit, "year": ""})
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
else:
    fig = px.line(medians, x="year", y="value", color="segment", color_discrete_sequence=[CYAN, PINK],
                  labels={"value": ind.unit, "year": "", "segment": ""})
if ind.threshold:
    fig.add_hline(y=ind.threshold, line_dash="dot", line_color=CRITICAL)
st.plotly_chart(style(fig, height=340), alt=f"{ind.label} median by segment")
st.caption("Median of the countries in each segment." + (" Dotted red line: EU alert threshold." if ind.threshold else ""))

# ── Top vs bottom ───────────────────────────────────────────────────────────
question(f"{ind.label}: who are the top and bottom performers?")
ranked = values(df, key, year).sort_values(ascending=False).rename("Value").reset_index()
ranked["Country"] = ranked["geo"].map(country_name)
c1, c2 = st.columns(2)
c1.markdown("**5 highest values**")
c1.dataframe(ranked.head(5)[["Country", "Value"]], hide_index=True, alt="Top 5",
             column_config={"Value": st.column_config.NumberColumn(format="%.1f%%")})
c2.markdown("**5 lowest values**")
c2.dataframe(ranked.tail(5)[["Country", "Value"]], hide_index=True, alt="Bottom 5",
             column_config={"Value": st.column_config.NumberColumn(format="%.1f%%")})
