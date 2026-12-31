"""Catalogue des indicateurs construits à partir du seul jeu « Financial balance sheets » (nasa_10_f_bs).

Une série du fichier est identifiée par 5 dimensions : unit, co_nco, sector, finpos, na_item
(+ freq et geo). Chaque indicateur indique comment il est obtenu : soit une série telle quelle,
soit un calcul entre séries (somme, ratio).

Seuils : tableau de bord de la procédure concernant les déséquilibres macroéconomiques (MIP),
version 2024, publiés par Eurostat :
https://ec.europa.eu/eurostat/web/macroeconomic-imbalances-procedure/information-data
"""

from __future__ import annotations

from dataclasses import dataclass

MIP_URL = "https://ec.europa.eu/eurostat/web/macroeconomic-imbalances-procedure/information-data"
DATASET_PAGE = "https://data.europa.eu/data/datasets/anss36kdyylqhmvb8qa2g?locale=en"


@dataclass(frozen=True)
class Indicator:
    key: str
    label: str
    unit: str
    pillar: str
    direction: int            # +1 : plus haut = plus risqué ; -1 : plus haut = plus solide ; 0 : descriptif
    threshold: float | None   # seuil d'alerte MIP (None = pas de seuil officiel)
    definition: str           # construction à partir des séries du fichier
    why: str                  # lecture métier


INDICATORS: list[Indicator] = [
    Indicator("fin_size", "Financial sector size", "% of GDP", "Financial sector", +1, None,
              "Financial assets of financial corporations (S12, non-consolidated) in % of GDP",
              "How big the financial system is relative to the economy: the larger it is, the larger the fallout of a shock."),
    Indicator("fin_leverage", "Financial sector leverage", "debt-to-equity, %", "Financial sector", +1, None,
              "(liabilities − equity) / equity of financial corporations (S12), million euro",
              "How much financial firms borrow for each euro of capital: thin capital buffers amplify losses."),
    Indicator("fin_growth", "Financial sector liabilities growth", "% change on previous year", "Financial sector", +1, None,
              "Annual change of total liabilities of financial corporations (S12)",
              "Very fast balance-sheet expansion is a classic sign of a credit boom."),
    Indicator("hh_debt", "Household debt", "% of GDP", "Private debt", +1, 55.0,
              "Loans + debt securities owed by households and NPISH (S14_S15), consolidated, % of GDP",
              "Heavily indebted households cut spending and default more when rates or unemployment rise."),
    Indicator("nfc_debt", "Corporate debt", "% of GDP", "Private debt", +1, 85.0,
              "Loans + debt securities owed by non-financial corporations (S11), consolidated, % of GDP",
              "High corporate debt weighs on investment and raises the risk of loan losses for banks."),
    Indicator("hh_net_worth", "Household financial net worth", "% of GDP", "Household resilience", -1, None,
              "Financial assets − liabilities of households and NPISH (S14_S15, BF90), % of GDP",
              "The financial cushion households can draw on: higher means more resilient."),
    Indicator("bank_share", "Banks' share of financial assets", "% of financial sector assets", "Structure", 0, None,
              "Central bank + deposit-taking corporations (S121 + S122_S123) / all financial corporations (S12)",
              "A bank-based system: risks sit on bank balance sheets, under direct supervision."),
    Indicator("insurance_share", "Insurers & pension funds' share", "% of financial sector assets", "Structure", 0, None,
              "Insurance corporations and pension funds (S128_S129) / all financial corporations (S12)",
              "Long-term savings: sensitive to interest-rate and market shocks."),
    Indicator("nonbank_share", "Investment funds & other intermediaries' share", "% of financial sector assets", "Structure", 0, None,
              "Investment funds (S124) + other financial intermediaries, auxiliaries, captive institutions (S125_S126_S127) / S12",
              "Non-bank finance ('shadow banking'): growing, less regulated, watched closely by the ECB."),
    Indicator("hh_deposit_share", "Deposits in household savings", "% of household financial assets", "Structure", 0, None,
              "Currency and deposits (F2) / total financial assets (F) of households and NPISH",
              "How households save: deposits are liquid and safe but earn little."),
]

BY_KEY = {i.key: i for i in INDICATORS}
PILLARS = ["Financial sector", "Private debt", "Household resilience"]  # familles du score composite

# ── Pays ─────────────────────────────────────────────────────────────────────
EU27 = {
    "AT": ("Austria", "AUT"), "BE": ("Belgium", "BEL"), "BG": ("Bulgaria", "BGR"),
    "CY": ("Cyprus", "CYP"), "CZ": ("Czechia", "CZE"), "DE": ("Germany", "DEU"),
    "DK": ("Denmark", "DNK"), "EE": ("Estonia", "EST"), "EL": ("Greece", "GRC"),
    "ES": ("Spain", "ESP"), "FI": ("Finland", "FIN"), "FR": ("France", "FRA"),
    "HR": ("Croatia", "HRV"), "HU": ("Hungary", "HUN"), "IE": ("Ireland", "IRL"),
    "IT": ("Italy", "ITA"), "LT": ("Lithuania", "LTU"), "LU": ("Luxembourg", "LUX"),
    "LV": ("Latvia", "LVA"), "MT": ("Malta", "MLT"), "NL": ("Netherlands", "NLD"),
    "PL": ("Poland", "POL"), "PT": ("Portugal", "PRT"), "RO": ("Romania", "ROU"),
    "SE": ("Sweden", "SWE"), "SI": ("Slovenia", "SVN"), "SK": ("Slovakia", "SVK"),
}
AGGREGATES = {"EU27_2020": "EU-27 aggregate"}

# Régions d'Europe (géoschéma des Nations unies ; Chypre rattachée à l'Europe du Sud)
REGIONS = {
    **dict.fromkeys(["DK", "EE", "FI", "IE", "LT", "LV", "SE"], "Northern Europe"),
    **dict.fromkeys(["AT", "BE", "DE", "FR", "LU", "NL"], "Western Europe"),
    **dict.fromkeys(["CY", "EL", "ES", "HR", "IT", "MT", "PT", "SI"], "Southern Europe"),
    **dict.fromkeys(["BG", "CZ", "HU", "PL", "RO", "SK"], "Central & Eastern Europe"),
}
assert set(REGIONS) == set(EU27)

# Zone euro en 2026 (la Bulgarie l'a rejointe le 1er janvier 2026)
EURO_AREA = {"AT", "BE", "BG", "CY", "DE", "EE", "EL", "ES", "FI", "FR", "HR", "IE", "IT",
             "LT", "LU", "LV", "MT", "NL", "PT", "SI", "SK"}

# Codes qualité Eurostat accolés aux valeurs
FLAGS = {
    "b": "break in time series", "c": "confidential", "d": "definition differs",
    "e": "estimated", "f": "forecast", "n": "not significant", "p": "provisional",
    "r": "revised", "s": "Eurostat estimate", "u": "low reliability", "z": "not applicable",
}
