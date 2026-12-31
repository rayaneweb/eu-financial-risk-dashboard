# EU Financial Stability Monitor

**A macroprudential risk dashboard for the 27 EU countries, 2005–2025.**

Europe's banks are safer than in 2008. But has financial risk gone away, or has it moved somewhere else?

This interactive dashboard tracks leverage, private debt, household resilience and the rise of non-bank finance,
using Eurostat's financial balance sheets. It is designed for a financial-stability analyst who has to decide
which countries and sectors to look at first.

`Python` · `Streamlit` · `pandas` · `Plotly`

## Key findings (2025)

- **Leverage is back down.** Median financial-sector leverage (debt-to-equity) peaked at 522% in 2008 and now
  stands at 301%.
- **Risk is moving outside banks.** Investment funds and other non-bank intermediaries hold 26% of financial-sector
  assets in the median country, against 15% in 2008. Their share rose in 21 of 27 countries.
- **Household debt remains high in seven countries.** The Netherlands, Denmark, Sweden, Finland, France, Luxembourg
  and Belgium exceed the EU alert threshold of 55% of GDP.
- **A rate rise would hit unevenly.** In a simulated 2-point rise affecting 30% of household debt, Dutch households
  would pay extra interest worth 0.56% of GDP a year, the highest in the EU.

2025 figures are partly provisional.

## What you can do with it

| Page | Purpose |
|---|---|
| **Overview** | See the main risk indicators, and the most fragile and most resilient countries |
| **Map & trends** | Map and rank countries, follow an indicator over time, spot atypical values |
| **Benchmark** | Compare a country with the EU median and the official alert thresholds |
| **Scorecard & what-if** | Rank countries by fragility score, change its weights, simulate an interest-rate rise |
| **Data explorer** | Search and export the data, check its quality |
| **Decision support** | Read the key insights, recommendations and limitations |

Sidebar filters set the year, country group, focus country and indicator.

## Quick start

Tested with Python 3.12. The clean dataset is included, so the app starts without any download.

```bash
git clone https://github.com/rayaneweb/eu-financial-risk-dashboard.git
cd eu-financial-risk-dashboard
python -m venv .venv
.venv\Scripts\activate          # macOS / Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

To rebuild the dataset from the Eurostat source (17 MB download):

```bash
python -m src.download
python -m src.clean
```

## Methodology

### Indicators

| Indicator | Definition | EU alert threshold |
|---|---|---|
| Financial sector size | Financial assets of financial corporations, % of GDP | – |
| Financial sector leverage | (Liabilities − equity) / equity | – |
| Financial sector liabilities growth | Annual % change | – |
| Household debt | Loans and debt securities, % of GDP | 55% |
| Corporate debt | Loans and debt securities of non-financial companies, % of GDP | 85% |
| Household financial net worth | Financial assets − liabilities, % of GDP | – |

Four further indicators describe the structure of the system: the shares of financial-sector assets held by banks,
by insurers and pension funds, and by non-banks, plus the share of deposits in household savings.

Debt is consolidated, as in the EU's
[Macroeconomic Imbalance Procedure](https://ec.europa.eu/eurostat/web/macroeconomic-imbalances-procedure/information-data),
which sets the two thresholds. Financial-sector indicators are non-consolidated.

### Fragility score

1. Each year, the six indicators in the table are converted into risk percentiles among the 27 countries
   (100 = riskiest). Household net worth is reversed, because a low value is a risk.
2. Percentiles are averaged within three families: financial sector, private debt and household resilience.
3. The score is the weighted average of the three families. Weights are equal by default and can be changed in the app.

### Interest-rate simulation

Extra annual interest (% of GDP) = debt (% of GDP) × share at variable rate × rate rise.

This is a simple accounting estimate. It ignores growth, inflation and central-bank reactions.

### Data quality

The pipeline reads 424,580 time series and keeps the 728 it needs. The resulting dataset covers the 27 countries and
the EU aggregate, with no missing values or duplicates. Two accounting identities are checked and hold for every
country and year. The 80 atypical values are flagged rather than removed: most reflect real financial hubs.

## Limitations

- **A high score is a warning signal, not a crisis forecast.** National totals cannot show which banks, funds or
  households are fragile.
- **The score is relative.** It ranks countries against each other, so a low score does not mean no risk.
- **Financial hubs distort some figures.** In countries such as Luxembourg, Malta, Ireland and Cyprus, part of the
  money only passes through.
- **Net worth moves with markets**, because it is measured at market value.

## Project structure

```
app.py              Entry point: settings, filters, navigation
pages/              The six dashboard pages
src/
├── download.py     Downloads the Eurostat file
├── clean.py        Cleans and checks the data, computes the indicators
├── indicators.py   Indicator definitions and thresholds
├── scoring.py      Fragility score and rate simulation
└── dashboard.py    Shared loading, filters and chart style
data/               Clean dataset and quality report
```

## Data sources

1. **Financial data:** Eurostat,
   [Financial balance sheets – annual data](https://data.europa.eu/data/datasets/anss36kdyylqhmvb8qa2g?locale=en)
   (`nasa_10_f_bs`). All ten indicators are computed from this dataset.
2. **Alert thresholds:** Eurostat,
   [Macroeconomic Imbalance Procedure scoreboard](https://ec.europa.eu/eurostat/web/macroeconomic-imbalances-procedure/information-data).
   It provides the household debt (55% of GDP) and corporate debt (85% of GDP) thresholds.

## Author

**Rayane Ait Braham** · [GitHub](https://github.com/rayaneweb)
