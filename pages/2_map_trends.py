"""Page 2 — Analysis (étape 4) : où et quand le risque se forme-t-il ?"""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.dashboard import (
    AMBER, BENCH, CRITICAL, CYAN, PINK, SEQ, SEQ_R,
    country_name, fmt, load_data, median_series, question, section, style,
)
from src.indicators import BY_KEY, EU27

df = load_data()
f = st.session_state["filters"]
year, members, focus, key = f["year"], f["members"], f["focus"], f["indicator"]
ind = BY_KEY[key]
data = df[(df["indicator"] == key) & (~df["is_aggregate"])]          # toutes les années, 27 pays
now = data[(data["year"] == year) & (data["geo"].isin(members))]     # année et groupe choisis

section(f"4 · Analysis — {ind.label}", f"{ind.pillar} · {ind.unit} · {ind.why}")

# ── Current → Previous → % change → Trend → Interpretation ─────────────────
series = data[data["geo"] == focus].set_index("year")["value"]
current, previous = series.get(year), series.get(year - 1)
five_years_ago = series.get(year - 5)
eu_median = data[data["year"] == year]["value"].median()

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"Current value — {country_name(focus)} {year}", fmt(current), border=True)
c2.metric(f"Previous value — {year - 1}", fmt(previous), border=True)
if previous:
    c3.metric("% change", f"{(current - previous) / abs(previous) * 100:+.1f}%", border=True)
if five_years_ago:
    c4.metric("5-year trend", f"{current - five_years_ago:+.1f} pp", border=True,
              delta_description=f"since {year - 5}")

if current is not None:
    position = "above" if current > eu_median else "below"
    if five_years_ago is None:
        trend = "too recent to judge (data start in 2005)"
    else:
        trend = "rising" if current > five_years_ago else "falling"
    alert = ""
    if ind.threshold:
        alert = (f" It is **above the EU alert threshold of {ind.threshold:g}%**." if current > ind.threshold
                 else f" It stays below the EU alert threshold of {ind.threshold:g}%.")
    st.markdown(
        f"**Interpretation:** in {year}, {country_name(focus)} is **{position} the EU median** "
        f"({fmt(eu_median)}); over the last five years the trend is **{trend}**.{alert}"
    )

# ── Carte ────────────────────────────────────────────────────────────────────
question("Where in the EU is the value highest today?")
cap = data[data["year"] == year]["value"].quantile(0.9)
very_skewed = data[data["year"] == year]["value"].max() > 3 * cap   # ex. Luxembourg pour la taille du secteur
fig = px.choropleth(
    now, locations="iso3", color="value", hover_name="country", scope="europe",
    color_continuous_scale=SEQ if ind.direction >= 0 else SEQ_R,
    range_color=(now["value"].min(), cap) if very_skewed else None,
    labels={"value": ind.unit},
)
fig.update_geos(lataxis_range=[34, 71], lonaxis_range=[-12, 35], bgcolor="rgba(0,0,0,0)",
                landcolor="#1A1C36", countrycolor="#2C2F55", showframe=False)
st.plotly_chart(style(fig, height=460, legend=False), alt=f"Map of {ind.label} in {year}")
st.caption("Lighter colour = more risk." + (f" Colour scale capped at {cap:,.0f}% (financial hubs are far above)."
                                             if very_skewed else ""))

# ── Classement ───────────────────────────────────────────────────────────────
question("Which countries rank highest and lowest?")
ranking = now.sort_values("value").copy()
ranking["status"] = "Other countries"
if ind.threshold:
    ranking.loc[ranking["value"] > ind.threshold, "status"] = "Above alert threshold"
ranking.loc[ranking["geo"] == focus, "status"] = "Focus country"
fig = px.bar(ranking, x="value", y="country", orientation="h", color="status",
             color_discrete_map={"Other countries": "#4B4E7A", "Above alert threshold": CRITICAL,
                                 "Focus country": CYAN},
             log_x=very_skewed, labels={"value": ind.unit, "country": ""},
             category_orders={"country": list(ranking["country"])[::-1]})  # valeur la plus haute en haut
fig.add_vline(x=now["value"].median(), line_dash="dash", line_color=BENCH, annotation_text="median")
if ind.threshold:
    fig.add_vline(x=ind.threshold, line_dash="dot", line_color=CRITICAL, annotation_text="alert threshold")
st.plotly_chart(style(fig, height=max(350, 22 * len(ranking) + 80)), alt=f"Ranking of countries by {ind.label}")

# ── Évolution dans le temps ─────────────────────────────────────────────────
question("How has it evolved since 2005, compared with the EU median?")
peers = st.multiselect("Compare with (max. 2 countries)", [g for g in EU27 if g != focus],
                       max_selections=2, format_func=country_name, key="trend_peers")
lines = data[data["geo"].isin([focus, *peers])][["year", "country", "value"]]
median = median_series(df, key, list(EU27)).rename("value").reset_index().assign(country="EU-27 median")
lines = pd.concat([lines, median])
colors = {country_name(g): c for g, c in zip([focus, *peers], [CYAN, PINK, AMBER])} | {"EU-27 median": BENCH}
fig = px.line(lines, x="year", y="value", color="country", markers=True, color_discrete_map=colors,
              log_y=very_skewed, labels={"value": ind.unit, "year": "", "country": ""})
if ind.threshold:
    fig.add_hline(y=ind.threshold, line_dash="dot", line_color=CRITICAL, annotation_text="EU alert threshold")
fig.add_vline(x=2008, line_dash="dot", line_color=BENCH, annotation_text="2008 crisis")
st.plotly_chart(style(fig, height=420), alt=f"{ind.label} over time")

# ── Distribution ─────────────────────────────────────────────────────────────
question("Is the whole EU moving, or only a few countries? Where are the anomalies?")
fig = px.box(data, x="year", y="value", points="outliers", hover_name="country",
             color_discrete_sequence=[CYAN], log_y=very_skewed, labels={"value": ind.unit, "year": ""})
st.plotly_chart(style(fig, height=380, legend=False), alt=f"Distribution of {ind.label} by year")
st.caption("Each box shows the 27 countries in one year (middle 50 % of countries); dots are atypical values. "
           "They are real data — mostly financial hubs such as Luxembourg, Malta, Ireland or Cyprus.")
