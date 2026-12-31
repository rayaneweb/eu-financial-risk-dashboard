"""Page 4 — Scorecard (classement composite) et what-if (simulation)."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard import (
    BENCH, CYAN, SEQ, country_name, load_data, question, scores_by_year, section, style,
)
from src.indicators import BY_KEY, INDICATORS, PILLARS
from src.scoring import DEFAULT_WEIGHTS, rate_shock

df = load_data()
f = st.session_state["filters"]
year, members, focus = f["year"], f["members"], f["focus"]

section("5 · Comparison — performance scorecard", "One fragility score per country, from 6 risk indicators")

# ── Méthode : normalisation, poids, hypothèses, limites ─────────────────────
with st.expander("How the score is built — normalisation, weights, assumptions, limitations", icon=":material/tune:"):
    st.markdown(
        "**Indicators** — " + "; ".join(
            f"*{p}*: " + ", ".join(i.label.lower() for i in INDICATORS if i.pillar == p) for p in PILLARS) + ".  \n"
        "**Normalisation** — each year, each indicator is turned into a *risk percentile* among the 27 countries "
        "(0 = safest, 100 = riskiest). For household net worth the order is reversed (a low cushion is risky).  \n"
        "**Formula** — Score = w₁ × Financial sector + w₂ × Private debt + w₃ × Household resilience, "
        "each family being the average of its indicators.  \n"
        "**Weights** — equal by default (1/3 each). **This is my choice, not an objective truth**: change them below.  \n"
        "**Limitations** — the score is *relative* (it ranks countries against each other, a low score does not mean "
        "no risk); structure indicators are descriptive and not included."
    )
    cols = st.columns(3)
    weights = {p: cols[i].slider(p, 0, 100, DEFAULT_WEIGHTS[p], key=f"w_{p}") for i, p in enumerate(PILLARS)}
    if sum(weights.values()) == 0:
        weights = DEFAULT_WEIGHTS

scores = scores_by_year(df, tuple(weights.items()))
now = scores[(scores["year"] == year) & (scores["geo"].isin(members))].copy()
now["country"] = now["geo"].map(country_name)

# ── Classement ───────────────────────────────────────────────────────────────
question("Which countries are the most fragile overall?")
now = now.sort_values("score")
now["color"] = (now["geo"] == focus).map({True: "Focus country", False: "Other countries"})
fig = px.bar(now, x="score", y="country", orientation="h", color="color", range_x=[0, 100],
             color_discrete_map={"Focus country": CYAN, "Other countries": "#4B4E7A"},
             labels={"score": "fragility score (0–100)", "country": "", "color": ""},
             category_orders={"country": list(now["country"])[::-1]})  # pays le plus fragile en haut
fig.add_vline(x=now["score"].median(), line_dash="dash", line_color=BENCH, annotation_text="median")
st.plotly_chart(style(fig, height=max(350, 22 * len(now) + 80)), alt="Ranking by fragility score")

# ── Heatmap par famille ─────────────────────────────────────────────────────
question("For each country, which family of risk drives the score?")
heat = now.sort_values("score", ascending=False).set_index("country")[PILLARS]
fig = px.imshow(heat, color_continuous_scale=SEQ, zmin=0, zmax=100, text_auto=".0f", aspect="auto")
fig.update_xaxes(side="top", title="")
fig.update_yaxes(title="")
st.plotly_chart(style(fig, height=max(350, 22 * len(heat) + 80), legend=False), alt="Score by risk family")

# ── Zones nécessitant une attention ─────────────────────────────────────────
question("Which areas require management attention?")
top_quarter = scores[scores["year"] == year]["score"].quantile(0.75)
attention = now[(now["score"] >= top_quarter) | (now["breaches"] > 0)].sort_values("score", ascending=False)
st.dataframe(
    pd.DataFrame({
        "Country": attention["country"],
        "Fragility score": attention["score"],
        "Weakest family": attention[PILLARS].idxmax(axis=1),
        "Alert thresholds breached": attention["breached"].replace("", "—"),
    }),
    hide_index=True, alt="Countries requiring attention",
    column_config={"Fragility score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.0f")},
)
st.caption("Listed: countries in the top quarter of the score, or above an official EU debt alert threshold.")

# ── Évolution du score ──────────────────────────────────────────────────────
question(f"Is {country_name(focus)} becoming more or less fragile?")
history = pd.concat([
    scores[scores["geo"] == focus][["year", "score"]].assign(line=country_name(focus)),
    scores.groupby("year", as_index=False)["score"].median().assign(line="EU median"),
])
fig = px.line(history, x="year", y="score", color="line", markers=True, range_y=[0, 100],
              color_discrete_map={country_name(focus): CYAN, "EU median": BENCH},
              labels={"score": "fragility score", "year": "", "line": ""})
st.plotly_chart(style(fig, height=320), alt=f"Fragility score of {country_name(focus)} over time")

# ── WHAT-IF ──────────────────────────────────────────────────────────────────
section("What-if analysis — an interest-rate rise", "SIMULATION — calculated scenario, not an observed outcome")
question("What if interest rates rose again: whose debt burden would grow most?")
c1, c2, c3 = st.columns(3)
debt = c1.segmented_control("Debt", ["hh_debt", "nfc_debt"], default="hh_debt",
                            format_func=lambda k: BY_KEY[k].label, key="shock_debt") or "hh_debt"
rise = c2.slider("Interest-rate rise (points)", 0.0, 4.0, 2.0, 0.25, key="shock_pp")
share = c3.slider("Share of debt at variable rate (%)", 5, 100, 30, 5, key="shock_share")

st.warning(f"**Simulation:** extra interest per year = debt (% of GDP) × {share}% × {rise:g} points. "
           "Simple accounting estimate that ignores growth, inflation and central-bank reactions.",
           icon=":material/science:")
sim = rate_shock(df, year, debt, rise, share / 100)
sim = sim[sim.index.isin(members)].head(15).reset_index()
sim["country"] = sim["geo"].map(country_name)
fig = px.bar(sim.iloc[::-1], x="extra_interest_pct_gdp", y="country", orientation="h",
             color_discrete_sequence=[CYAN],
             labels={"extra_interest_pct_gdp": "simulated extra interest per year (% of GDP)", "country": ""})
st.plotly_chart(style(fig, height=430, legend=False), alt="Simulated extra interest cost by country")
if not sim.empty:
    st.markdown(f"**Simulated result:** {sim['country'].iloc[0]} would pay the most, "
                f"**+{sim['extra_interest_pct_gdp'].iloc[0]:.2f}% of GDP** of extra interest per year.")
