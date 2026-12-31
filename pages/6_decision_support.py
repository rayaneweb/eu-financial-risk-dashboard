"""Page 6 — Decision Support / Recommendations (étapes 6 et 7 du récit).

Tous les chiffres sont calculés à partir des données : si Eurostat met à jour le jeu, le texte suit.
"""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard import CRITICAL, CYAN, PINK, country_name, load_data, scores_by_year, section, style, values
from src.scoring import DEFAULT_WEIGHTS, rate_shock

df = load_data()
FIRST, LAST = int(df["year"].min()), int(df["year"].max())


def names(geos) -> str:
    return ", ".join(country_name(g) for g in geos) or "none"


def eu_median(key: str) -> pd.Series:
    """Médiane des 27 pays pour chaque année."""
    return df[(df["indicator"] == key) & (~df["is_aggregate"])].groupby("year")["value"].median()


# ── Chiffres utilisés dans le texte ─────────────────────────────────────────
leverage, household_debt, net_worth = eu_median("fin_leverage"), eu_median("hh_debt"), eu_median("hh_net_worth")
peak_year = int(leverage.idxmax())
nonbank, banks = eu_median("nonbank_share"), eu_median("bank_share")

size = values(df, "fin_size", LAST).sort_values(ascending=False)
hubs = size[size > 1000].index          # secteur financier > 10 fois le PIB
nonbank_now = values(df, "nonbank_share", LAST)
rising = int((nonbank_now > values(df, "nonbank_share", 2008)).sum())

hh_now = values(df, "hh_debt", LAST).sort_values(ascending=False)
hh_above = hh_now[hh_now > 55]
nfc_above = values(df, "nfc_debt", LAST).loc[lambda s: s > 85].index
net_worth_now = values(df, "hh_net_worth", LAST)
shock = rate_shock(df, LAST, "hh_debt", 2.0, 0.30)

scores = scores_by_year(df, tuple(DEFAULT_WEIGHTS.items()))
top5 = scores[scores["year"] == LAST].nsmallest(5, "rank")["geo"]

st.title("Decision Support / Recommendations")
st.caption(f"Evidence from the 27 EU countries, {FIRST}–{LAST}. Every figure below is computed from the data.")

# ═════════════════════════ 6 · KEY INSIGHT ═════════════════════════
section("6 · Key insight — Three Key Insights", "What important pattern has been discovered?")
c1, c2, c3 = st.columns(3)

with c1, st.container(border=True, height="stretch"):
    st.markdown("**1. Banks and households have reduced their debt since 2008**")
    st.markdown(
        f"Median financial-sector leverage peaked at **{leverage[peak_year]:.0f}%** in {peak_year} and is "
        f"**{leverage[LAST]:.0f}%** in {LAST}. Median household debt is down to **{household_debt[LAST]:.0f}%** "
        f"of GDP, while household financial net worth rose from {net_worth[FIRST]:.0f}% to "
        f"**{net_worth[LAST]:.0f}%** of GDP."
    )
    st.caption("EU median financial-sector leverage (%)")
    fig = px.line(leverage.reset_index(), x="year", y="value", markers=True, color_discrete_sequence=[CYAN],
                  labels={"value": "", "year": ""})
    st.plotly_chart(style(fig, height=220, legend=False), alt="EU median leverage over time")

with c2, st.container(border=True, height="stretch"):
    st.markdown("**2. Risk is moving from banks to non-bank finance**")
    st.markdown(
        f"Investment funds and other non-bank intermediaries hold **{nonbank[LAST]:.0f}%** of financial assets "
        f"(EU median) against {nonbank[2008]:.0f}% in 2008; their share rose in **{rising} of 27** countries. "
        f"In the financial hubs (**{names(hubs)}**) the financial sector is more than 10 times GDP and "
        "largely non-bank, so less supervised."
    )
    shares = pd.concat([banks.rename("Banks"), nonbank.rename("Non-banks")], axis=1).reset_index()
    st.caption("EU median share of financial assets (%)")
    fig = px.line(shares, x="year", y=["Banks", "Non-banks"], color_discrete_sequence=[CYAN, PINK],
                  labels={"value": "", "year": "", "variable": ""})
    st.plotly_chart(style(fig, height=220), alt="Share of financial assets held by banks and non-banks")

with c3, st.container(border=True, height="stretch"):
    st.markdown("**3. Household debt is still high in Northern and Western Europe**")
    st.markdown(
        f"**{len(hh_above)} countries** are above the 55%-of-GDP alert threshold in {LAST}: {names(hh_above.index)}. "
        f"Their households also have large savings (median net worth **{net_worth_now[hh_above.index].median():.0f}%** "
        f"of GDP vs {net_worth_now.median():.0f}% in the EU). Simulation: +2 points on 30% of the debt would cost "
        f"{country_name(shock.index[0])} **+{shock['extra_interest_pct_gdp'].iloc[0]:.2f}% of GDP** a year."
    )
    top10 = hh_now.head(10).rename("value").reset_index()
    top10["country"] = top10["geo"].map(country_name)
    st.caption(f"Household debt, top 10 in {LAST} (% of GDP) — red line: 55% threshold")
    fig = px.bar(top10.iloc[::-1], x="value", y="country", orientation="h", color_discrete_sequence=[CYAN],
                 labels={"value": "", "country": ""})
    fig.add_vline(x=55, line_dash="dot", line_color=CRITICAL)
    st.plotly_chart(style(fig, height=220, legend=False), alt="Ten highest household debt ratios")

# ═════════════════════════ 7 · DECISION SUPPORT ═════════════════════════
section("7 · Decision support — Two Recommendations", "What should a decision-maker investigate or do next?")
r1, r2 = st.columns(2)
with r1, st.container(border=True, height="stretch"):
    st.markdown("**1. Extend financial-stability monitoring to investment funds**")
    st.markdown(
        f"Priority countries: **{names(hubs)}**. Collect regular data on the liquidity and leverage of investment "
        "funds and run stress tests of large withdrawals by investors.  \n"
        "*Evidence:* insight 2 · *Benchmark* page (bank-based or market-based?)."
    )
with r2, st.container(border=True, height="stretch"):
    st.markdown("**2. Keep limits on mortgage lending where household debt is above 55% of GDP**")
    st.markdown(
        f"Priority countries: **{names(hh_above.index)}**. Keep or tighten caps on loan size and monthly repayments "
        "compared with income, and test banks' mortgage books against a +2-point rate rise.  \n"
        f"*Evidence:* insight 3 · *Scorecard & what-if* page. Overall most fragile countries in {LAST}: "
        f"**{names(top5)}**."
    )

section("One Limitation", "What should the decision-maker NOT conclude from these data?")
with st.container(border=True):
    st.markdown(
        "**A high score or a threshold breach is a warning signal, not a prediction of a crisis.** The data are "
        "country-wide totals: they cannot show *which* banks, funds or households are fragile. Some figures are "
        f"inflated by multinational companies and funds that are only registered in a country — in the financial hubs "
        f"({names(hubs)}), the size of the financial sector and part of the corporate debt (above 85% of GDP in "
        f"{names([g for g in nfc_above if g in hubs])}) reflect money that only passes through. The score is relative and its "
        f"weights are my choice, and {LAST} values are partly provisional."
    )
