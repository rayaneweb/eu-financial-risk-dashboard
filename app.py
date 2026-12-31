"""
EU Financial Stability Monitor — Streamlit BI dashboard
Auteur : Rayane Ait Braham

Lancer :
    pip install -r requirements.txt
    streamlit run app.py

Les données (data/dataset.csv) sont produites par le pipeline src/ :
    python -m src.download   # « Financial balance sheets » (Eurostat, data.europa.eu) -> data/raw/
    python -m src.clean      # nettoyage + indicateurs -> data/dataset.csv + data/quality_report.json
"""

import streamlit as st

from src.dashboard import load_data, sidebar_filters

# ───────────────────────── CONFIG ─────────────────────────
TITLE = "EU Financial Stability Monitor"
AUTHOR = "Rayane Ait Braham"

st.set_page_config(page_title=TITLE, page_icon=":material/account_balance:", layout="wide")

# Touches visuelles reprises du portfolio (couleurs et polices : .streamlit/config.toml)
st.html(
    """
<style>
.hero-name { font-family:'Unbounded',sans-serif; font-weight:700; font-size:clamp(1.9rem,4.2vw,3.1rem);
  line-height:1.05; letter-spacing:-0.03em; margin:.2rem 0 .7rem 0;
  background:linear-gradient(95deg,#FFFFFF 5%,#FF8FB8 55%,#56E0FF 100%);
  -webkit-background-clip:text; background-clip:text; color:transparent; }
.hero-role { font-size:1.05rem; color:#56E0FF; font-weight:600; margin-bottom:.4rem; }
.sec { margin-top:1.8rem; padding-top:.7rem; border-top:1px solid rgba(255,255,255,.11); position:relative; }
.sec:before { content:""; position:absolute; left:0; top:-1px; width:64px; height:2px;
  background:#FF4D8D; box-shadow:0 0 12px #FF4D8D; }
.sec h3 { margin:.2rem 0 .1rem 0; }
.sec p { color:#8E8DB3; margin:0; }
</style>
"""
)

df = load_data()
st.session_state["filters"] = sidebar_filters(df)

pages = [
    st.Page("pages/1_overview.py", title="Overview", icon=":material/dashboard:", default=True),
    st.Page("pages/2_map_trends.py", title="Map & trends", icon=":material/public:"),
    st.Page("pages/3_benchmark.py", title="Benchmark", icon=":material/compare_arrows:"),
    st.Page("pages/4_scorecard.py", title="Scorecard & what-if", icon=":material/leaderboard:"),
    st.Page("pages/5_data_explorer.py", title="Data explorer", icon=":material/table_view:"),
    st.Page("pages/6_decision_support.py", title="Decision Support / Recommendations", icon=":material/lightbulb:"),
]
st.navigation(pages, position="top").run()

st.divider()
st.caption(
    f"{AUTHOR} · Source: Eurostat, *Financial balance sheets – annual data* "
    "(nasa_10_f_bs), published on [data.europa.eu](https://data.europa.eu/data/datasets/anss36kdyylqhmvb8qa2g?locale=en)."
)
