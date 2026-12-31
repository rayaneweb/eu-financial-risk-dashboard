"""Page 1 — Hook, Context, Executive KPIs (étapes 1 à 3 du récit demandé)."""

import streamlit as st

from src.dashboard import (
    country_name, fmt, fmt_pp, load_data, median_series, scores_by_year, section, values,
)
from src.indicators import BY_KEY, REGIONS
from src.scoring import DEFAULT_WEIGHTS

df = load_data()
f = st.session_state["filters"]
year, members, group = f["year"], f["members"], f["group"]

# ── 1 · HOOK : pourquoi ce problème compte ──────────────────────────────────
st.html('<div class="hero-name">EU Financial Stability Monitor</div>')
section("1 · Hook — why does this problem matter?")
st.markdown(
    "In 2008, over-indebted households and over-leveraged banks turned a US housing crash into a European crisis. "
    "Banks have rebuilt their capital since — but money has moved to **investment funds and other non-bank "
    "institutions**, and some countries still carry very high **household or corporate debt**. "
    "**Has financial risk gone away, or has it just moved somewhere else?**"
)

# ── 2 · CONTEXT : décideur, questions, données ──────────────────────────────
section("2 · Context — who is it for, and what does the dataset describe?")
c1, c2, c3 = st.columns(3)
with c1, st.container(border=True, height="stretch"):
    st.markdown("**:material/person: Decision-maker**")
    st.markdown(
        "A **financial-stability analyst** at a macroprudential authority (e.g. France's Haut Conseil de stabilité "
        "financière, a national central bank or the ECB).  \n"
        "**Decisions:** which countries and sectors to monitor first, whether to tighten mortgage-lending rules, "
        "whether supervision must extend to non-bank finance."
    )
with c2, st.container(border=True, height="stretch"):
    st.markdown("**:material/help: Business questions**")
    st.markdown(
        "1. Where in the EU is financial fragility highest today?\n"
        "2. How has it evolved since 2005?\n"
        "3. How does a country compare with the EU median and the official alert thresholds?\n"
        "4. Has risk moved from banks to non-bank finance?\n"
        "5. What if interest rates rose again?"
    )
with c3, st.container(border=True, height="stretch"):
    st.markdown("**:material/database: Dataset**")
    st.markdown(
        "**Financial balance sheets – annual data** (Eurostat, published on data.europa.eu): financial assets and "
        "debts of banks, insurers, funds, households and companies, for each EU country, 2005–2025.  \n"
        "**10 indicators** built from it, in 4 families. Two have an official EU alert threshold."
    )

# ── 3 · EXECUTIVE KPIs : que se passe-t-il ? ────────────────────────────────
section(f"3 · Executive overview — what is happening in {year}?",
        f"Median of {group} ({len(members)} countries). Arrows compare with {year - 1}: "
        "red = towards more risk, green = towards less risk.")

KPIS = ["fin_leverage", "fin_growth", "hh_debt", "nfc_debt", "hh_net_worth", "nonbank_share"]
with st.grid(3, gap="medium"):
    for k in KPIS:
        ind = BY_KEY[k]
        trend = median_series(df, k, members)
        current, previous = trend.get(year), trend.get(year - 1)
        st.metric(
            label=f"Median {ind.label.lower()}",
            value=fmt(current),
            delta=fmt_pp(current - previous) if previous is not None else None,
            delta_color={1: "inverse", -1: "normal", 0: "off"}[ind.direction],
            delta_description=f"vs {year - 1}",
            help=f"{ind.unit}. {ind.why}",
            chart_data=trend.loc[:year].tolist(),
            border=True,
            height="stretch",
        )

# Meilleur / moins bon pays et région, moyenne, nombre d'observations
scores = scores_by_year(df, tuple(DEFAULT_WEIGHTS.items()))
sc = scores[(scores["year"] == year) & (scores["geo"].isin(members))].sort_values("score")
by_region = sc.assign(region=sc["geo"].map(REGIONS)).groupby("region")["score"].mean().sort_values()
above = sum((values(df, k, year, members) > BY_KEY[k].threshold).sum() for k in ["hh_debt", "nfc_debt"])

with st.container(horizontal=True):
    st.metric("Total observations", f"{len(df):,}", border=True,
              delta_description="10 indicators × (27 countries + EU aggregate) × 21 years")
    st.metric("Most resilient country", country_name(sc.iloc[0]["geo"]),
              f"fragility score {sc.iloc[0]['score']:.0f}/100", delta_color="off", border=True)
    st.metric("Most fragile country", country_name(sc.iloc[-1]["geo"]),
              f"fragility score {sc.iloc[-1]['score']:.0f}/100", delta_color="off", border=True)
    st.metric("Best region", by_region.index[0], f"average score {by_region.iloc[0]:.0f}", delta_color="off",
              border=True)
    st.metric("Weakest region", by_region.index[-1], f"average score {by_region.iloc[-1]:.0f}", delta_color="off",
              border=True)
    st.metric("Average fragility score", f"{sc['score'].mean():.0f}/100", border=True,
              delta_description="0 = least fragile, 100 = most fragile")
    st.metric("Debt alert thresholds breached", int(above), border=True,
              delta_description="household > 55% or corporate > 85% of GDP")

st.info(
    "**Next steps of the story:** *Map & trends* (4 · Analysis) → *Benchmark* and *Scorecard* (5 · Comparison) → "
    "*Decision Support* (6 · Key insight, 7 · Decision support). *Data explorer* shows every data point and the quality checks.",
    icon=":material/route:",
)
