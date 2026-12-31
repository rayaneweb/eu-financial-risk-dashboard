"""Page 5 — Data explorer : tableau interactif, export, source et qualité des données."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard import SEQ, country_name, load_data, load_quality, section, style
from src.indicators import BY_KEY, DATASET_PAGE, INDICATORS, MIP_URL

df = load_data()
q = load_quality()
f = st.session_state["filters"]

section("Data explorer", "Every clean data point behind the charts — filter, search and export")

# ── Tableau interactif ──────────────────────────────────────────────────────
c1, c2 = st.columns(2)
chosen = c1.multiselect("Indicators", [i.key for i in INDICATORS], default=[f["indicator"]],
                        format_func=lambda k: BY_KEY[k].label, key="exp_inds")
years = c2.slider("Years", 2005, int(df["year"].max()), (2005, int(df["year"].max())), key="exp_years")
only_outliers = st.toggle("Show only atypical values", key="exp_outliers")

view = df[df["indicator"].isin(chosen or [f["indicator"]])
          & df["year"].between(*years)
          & df["geo"].isin(f["members"])]
if only_outliers:
    view = view[view["outlier"]]

table = pd.DataFrame({
    "Country": view["country"],
    "Region": view["region"],
    "Year": view["year"],
    "Indicator": view["indicator"].map(lambda k: BY_KEY[k].label),
    "Value": view["value"],
    "Unit": view["indicator"].map(lambda k: BY_KEY[k].unit),
    "Eurostat flag": view["flag_label"],
    "Atypical value": view["outlier"],
})
st.markdown(f"**{len(table):,} rows** · {f['group']}")
st.dataframe(table, hide_index=True, height=400, alt="Clean dataset",
             column_config={"Year": st.column_config.NumberColumn(format="%d"),
                            "Value": st.column_config.NumberColumn(format="%.1f")})
c1, c2 = st.columns(2)
c1.download_button("Download this selection (CSV)", table.to_csv(index=False).encode("utf-8"),
                   file_name="selection.csv", icon=":material/download:")
c2.download_button("Download the full clean dataset (CSV)", df.to_csv(index=False).encode("utf-8"),
                   file_name="dataset.csv", icon=":material/database:")

# ── Source ───────────────────────────────────────────────────────────────────
section("Data source")
st.markdown(
    f"**Financial balance sheets – annual data** (Eurostat, code `nasa_10_f_bs`) — [dataset page on "
    f"data.europa.eu]({DATASET_PAGE}).  \n"
    f"Raw file: {q['series_in_file']:,} time series; the pipeline keeps the **{q['series_kept']}** it needs for the "
    f"27 EU countries. Alert thresholds: EU Macroeconomic Imbalance Procedure scoreboard ([Eurostat]({MIP_URL}))."
)
st.dataframe(
    pd.DataFrame([{"Indicator": i.label, "Unit": i.unit, "How it is built": i.definition,
                   "Alert threshold": f"{i.threshold:g}%" if i.threshold else "—"} for i in INDICATORS]),
    hide_index=True, alt="Indicator definitions",
)

# ── Qualité ──────────────────────────────────────────────────────────────────
section("Data quality", "Results of the checks run by src/clean.py")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Clean rows", f"{q['rows']:,}", border=True)
c2.metric("Missing values", q["missing_values"], border=True)
c3.metric("Duplicates", q["duplicates"], border=True)
c4.metric("Impossible values", q["impossible_negative_values"], border=True)

checks = pd.DataFrame(q["accounting_checks"])
checks["result"] = checks["passed"].astype(str) + " / " + checks["checked"].astype(str) + " country-years"
st.dataframe(checks[["check", "result"]], hide_index=True, alt="Accounting consistency checks",
             column_config={"check": "Accounting consistency check", "result": "Passed (gap < 0.5 %)"})

coverage = pd.DataFrame(q["coverage"]).T
coverage.index = [BY_KEY[k].label for k in coverage.index]
fig = px.imshow(coverage, color_continuous_scale=SEQ, zmin=0, zmax=27, text_auto=True, aspect="auto")
fig.update_layout(title="Coverage: number of countries with a value (out of 27)", coloraxis_showscale=False)
st.plotly_chart(style(fig, height=360, legend=False), alt="Coverage by indicator and year")

st.markdown(
    f"""
**Cleaning steps** (`src/clean.py`)
1. **Filtered reading** — the raw file is read line by line; only the useful series are kept.
2. **Reshape** — one column per year → one row per country, year and series (*wide → long*).
3. **Values and quality flags** — `"1234.5 p"` → value 1234.5 + flag *provisional*; `":"` → missing value.
4. **Quality checks** — missing values, duplicates, impossible negative values, two accounting identities.
5. **Indicators** — 10 indicators computed from the series (sums and ratios).
6. **Atypical values** — outside [Q1 − 3 × IQR ; Q3 + 3 × IQR] among the 27 countries of the same year:
   **{q['outlier_count']} values flagged and kept**, because they are real
   ({"; ".join(f"{BY_KEY[k].label.lower()}: {', '.join(country_name(g) for g in geos)}" for k, geos in q['outliers'].items())}).

**Assumptions** — fiscal year = calendar year; debt indicators are *consolidated* (as in the EU scoreboard);
financial-sector indicators are *non-consolidated*; {q['year_range'][1]} values are partly provisional
(Eurostat flags: {", ".join(f"{k}: {v}" for k, v in q['flag_counts'].items())}).
"""
)
