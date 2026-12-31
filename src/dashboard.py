"""Fonctions partagées par les pages : chargement des données (en cache), filtres, formats, style."""

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src.indicators import BY_KEY, EU27, EURO_AREA, INDICATORS, REGIONS
from src.scoring import fragility_scores

DATA = Path(__file__).resolve().parents[1] / "data"

# ── Couleurs (palette testée pour le daltonisme et le contraste sur fond sombre) ──
CYAN, PINK, AMBER = "#139CC0", "#E5407C", "#C98500"   # pays choisi, comparaisons
CRITICAL = "#D03B3B"                                   # au-dessus d'un seuil d'alerte
BENCH = "#9A99BD"                                      # repère (médiane UE)
INK, MUTED, GRID = "#E9E8FF", "#8E8DB3", "#23264A"
SEQ = ["#2A1530", "#6E2357", "#BC3672", "#F27CA4", "#FBD3E2"]  # sombre = faible, clair = élevé
SEQ_R = SEQ[::-1]                                              # inversée (plus haut = plus solide)

GROUPS = ["European Union (27)", "Euro area", "Non-euro area", *sorted(set(REGIONS.values()))]


# ── Données (mises en cache : lues une seule fois) ──────────────────────────
@st.cache_data
def load_data() -> pd.DataFrame:
    df = pd.read_csv(DATA / "dataset.csv")
    df[["flag", "flag_label"]] = df[["flag", "flag_label"]].fillna("")
    return df


@st.cache_data
def load_quality() -> dict:
    return json.loads((DATA / "quality_report.json").read_text(encoding="utf-8"))


@st.cache_data
def scores_by_year(df: pd.DataFrame, weights: tuple) -> pd.DataFrame:
    """Score de fragilité de chaque pays pour chaque année (recalculé seulement si les poids changent)."""
    frames = [fragility_scores(df, y, dict(weights)).reset_index().assign(year=y) for y in sorted(df["year"].unique())]
    return pd.concat(frames, ignore_index=True)


# ── Filtres de la barre latérale ────────────────────────────────────────────
def group_members(group: str) -> list[str]:
    """Pays d'un groupe : UE, zone euro, hors zone euro ou une région."""
    if group == "European Union (27)":
        return sorted(EU27)
    if group == "Euro area":
        return sorted(EURO_AREA)
    if group == "Non-euro area":
        return sorted(set(EU27) - EURO_AREA)
    return sorted(code for code, region in REGIONS.items() if region == group)


def country_name(geo: str) -> str:
    return EU27[geo][0] if geo in EU27 else geo


def sidebar_filters(df: pd.DataFrame) -> dict:
    years = sorted(df["year"].unique())
    with st.sidebar:
        st.markdown("### Filters")
        year = st.select_slider("Year", years, value=years[-1], key="f_year")
        group = st.selectbox("Country group (drill-down)", GROUPS, key="f_group",
                             help="Drill-down: EU → euro area or region → country")
        members = group_members(group)
        focus = st.selectbox("Focus country", members, index=members.index("FR") if "FR" in members else 0,
                             format_func=country_name, key=f"f_focus_{group}")
        indicator = st.selectbox("Indicator", [i.key for i in INDICATORS], key="f_ind",
                                 format_func=lambda k: BY_KEY[k].label)
        st.caption("These filters apply to every page.")
    return {"year": year, "group": group, "members": members, "focus": focus, "indicator": indicator}


# ── Petits calculs réutilisés ───────────────────────────────────────────────
def values(df: pd.DataFrame, key: str, year: int, members: list[str] | None = None) -> pd.Series:
    """Valeur d'un indicateur pour chaque pays, une année donnée."""
    rows = df[(df["indicator"] == key) & (df["year"] == year) & (~df["is_aggregate"])]
    if members is not None:
        rows = rows[rows["geo"].isin(members)]
    return rows.set_index("geo")["value"]


def median_series(df: pd.DataFrame, key: str, members: list[str]) -> pd.Series:
    """Médiane d'un groupe de pays, pour chaque année."""
    rows = df[(df["indicator"] == key) & (df["geo"].isin(members))]
    return rows.groupby("year")["value"].median()


# ── Formats et mise en page ─────────────────────────────────────────────────
def fmt(v) -> str:
    """Tous les indicateurs sont des pourcentages."""
    return "n/a" if v is None or pd.isna(v) else f"{v:,.1f}%"


def fmt_pp(v) -> str | None:
    """Écart en points de pourcentage (None : pas de flèche affichée)."""
    return None if v is None or pd.isna(v) else f"{v:+.1f} pp"


def section(title: str, subtitle: str = "") -> None:
    st.html(f'<div class="sec"><h3>{title}</h3><p>{subtitle}</p></div>')


def question(text: str) -> None:
    """Question analytique à laquelle répond le graphique qui suit."""
    st.caption(f":material/help: **Question answered:** {text}")


def style(fig, height: int = 380, legend: bool = True):
    """Même style pour tous les graphiques Plotly (fond transparent, couleurs du thème)."""
    fig.update_layout(
        height=height, showlegend=legend, margin=dict(l=8, r=8, t=40, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Manrope, sans-serif", color=INK, size=13),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title_text=""),
    )
    fig.update_xaxes(gridcolor=GRID, tickfont_color=MUTED)
    fig.update_yaxes(gridcolor=GRID, tickfont_color=MUTED)
    return fig
