"""Nettoyage du jeu de données et calcul des indicateurs.

Usage :
    python -m src.clean

Entrée  : data/raw/nasa_10_f_bs.tsv.gz   (fichier Eurostat brut, 424 580 séries)
Sorties : data/dataset.csv               (données propres, format long)
          data/quality_report.json       (résultat de chaque contrôle)

Étapes :
    1. lire le fichier brut en ne gardant que les séries utiles ;
    2. passer du format large (une colonne par année) au format long ;
    3. séparer la valeur et son code qualité Eurostat ("1234.5 p" -> 1234.5 + "p") ;
    4. contrôler la qualité : valeurs manquantes, doublons, valeurs impossibles, cohérence comptable ;
    5. calculer les indicateurs ;
    6. repérer les valeurs atypiques (règle de l'écart interquartile) ;
    7. enregistrer.
"""

import gzip
import json
from pathlib import Path

import pandas as pd

from src.indicators import EU27, EURO_AREA, FLAGS, REGIONS

ROOT = Path(__file__).resolve().parents[1]
RAW_FILE = ROOT / "data" / "raw" / "nasa_10_f_bs.tsv.gz"
OUT_CSV = ROOT / "data" / "dataset.csv"
OUT_REPORT = ROOT / "data" / "quality_report.json"

FIRST_YEAR = 2005
COUNTRIES = list(EU27) + ["EU27_2020"]  # 27 pays + agrégat UE

# Séries utiles : nom -> (unit, co_nco, sector, finpos, na_item)
# unit    : MIO_EUR = millions d'euros, PC_GDP = % du PIB, PCH_PRE = % de variation sur un an
# co_nco  : CO = consolidé, NCO = non consolidé
# sector  : S12 = sociétés financières, S11 = entreprises, S14_S15 = ménages…
# finpos  : ASS = actifs, LIAB = passifs
# na_item : F = total, F2 = dépôts, F3 = titres de dette, F4 = crédits, F5 = actions, BF90 = valeur nette
SERIES = {
    "fin_assets_gdp":  ("PC_GDP",  "NCO", "S12",            "ASS",  "F"),
    "fin_assets":      ("MIO_EUR", "NCO", "S12",            "ASS",  "F"),
    "fin_liab":        ("MIO_EUR", "NCO", "S12",            "LIAB", "F"),
    "fin_equity":      ("MIO_EUR", "NCO", "S12",            "LIAB", "F5"),
    "fin_liab_growth": ("PCH_PRE", "NCO", "S12",            "LIAB", "F"),
    "cb_assets":       ("MIO_EUR", "NCO", "S121",           "ASS",  "F"),
    "bank_assets":     ("MIO_EUR", "NCO", "S122_S123",      "ASS",  "F"),
    "fund_assets":     ("MIO_EUR", "NCO", "S124",           "ASS",  "F"),
    "ofi_assets":      ("MIO_EUR", "NCO", "S125_S126_S127", "ASS",  "F"),
    "icpf_assets":     ("MIO_EUR", "NCO", "S128_S129",      "ASS",  "F"),
    "hh_debt_gdp":     ("PC_GDP",  "CO",  "S14_S15",        "LIAB", "F3_F4"),
    "nfc_f3_gdp":      ("PC_GDP",  "CO",  "S11",            "LIAB", "F3"),
    "nfc_f4_gdp":      ("PC_GDP",  "CO",  "S11",            "LIAB", "F4"),
    "hh_networth_gdp": ("PC_GDP",  "NCO", "S14_S15",        "LIAB", "BF90"),
    "hh_networth":     ("MIO_EUR", "NCO", "S14_S15",        "LIAB", "BF90"),
    "hh_assets":       ("MIO_EUR", "NCO", "S14_S15",        "ASS",  "F"),
    "hh_liab":         ("MIO_EUR", "NCO", "S14_S15",        "LIAB", "F"),
    "hh_deposits":     ("MIO_EUR", "NCO", "S14_S15",        "ASS",  "F2"),
}
# Pour le contrôle « total des actifs = somme des 8 catégories d'instruments » (secteur financier)
for item in ["F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]:
    SERIES[f"fin_assets_{item}"] = ("MIO_EUR", "NCO", "S12", "ASS", item)

# Une valeur négative est impossible pour un encours d'actifs ou de dettes
CAN_BE_NEGATIVE = {"fin_liab_growth", "hh_networth_gdp", "hh_networth", "fin_assets_F7"}


# ── 1. Lecture filtrée ───────────────────────────────────────────────────────
def read_raw() -> tuple[pd.DataFrame, int]:
    """Lit le fichier ligne par ligne et ne garde que les séries de SERIES pour nos pays."""
    wanted = {key: name for name, key in SERIES.items()}
    rows = []
    n_series = 0
    with gzip.open(RAW_FILE, "rt", encoding="utf-8") as file:
        header = file.readline().rstrip("\n").split("\t")
        years = [h.strip() for h in header[1:]]
        for line in file:
            n_series += 1
            cells = line.rstrip("\n").split("\t")
            freq, unit, co_nco, sector, finpos, na_item, geo = cells[0].split(",")
            name = wanted.get((unit, co_nco, sector, finpos, na_item))
            if name and geo in COUNTRIES:
                rows.append([name, geo] + cells[1:])
    wide = pd.DataFrame(rows, columns=["series", "geo"] + years)
    return wide, n_series


# ── 2 et 3. Format long + valeur / code qualité ─────────────────────────────
def to_long(wide: pd.DataFrame) -> pd.DataFrame:
    long = wide.melt(id_vars=["series", "geo"], var_name="year", value_name="raw")
    long["year"] = long["year"].astype(int)
    long = long[long["year"] >= FIRST_YEAR]
    # "1234.5 p" -> nombre "1234.5" + code "p" ;  ":" -> valeur manquante
    parts = long["raw"].str.strip().str.extract(r"^([-\d.]+|:)\s*([a-z]*)$")
    long["value"] = pd.to_numeric(parts[0], errors="coerce")
    long["flag"] = parts[1].fillna("")
    return long.drop(columns="raw")


# ── 4. Contrôles qualité ─────────────────────────────────────────────────────
def quality_checks(long: pd.DataFrame, report: dict) -> pd.DataFrame:
    report["missing_values"] = int(long["value"].isna().sum())

    duplicates = long.duplicated(["series", "geo", "year"])
    report["duplicates"] = int(duplicates.sum())
    long = long[~duplicates]

    impossible = ~long["series"].isin(CAN_BE_NEGATIVE) & (long["value"] < 0)
    report["impossible_negative_values"] = int(impossible.sum())
    long.loc[impossible, "value"] = None
    return long


def accounting_checks(v: pd.DataFrame, report: dict) -> None:
    """Deux identités comptables qui doivent être vraies si les données sont cohérentes."""
    # a. total des actifs du secteur financier = somme des 8 catégories d'instruments
    instruments = v[[f"fin_assets_F{i}" for i in range(1, 9)]].sum(axis=1)
    gap_a = (instruments - v["fin_assets"]).abs() / v["fin_assets"]
    # b. valeur nette des ménages = actifs - passifs
    gap_b = (v["hh_networth"] - (v["hh_assets"] - v["hh_liab"])).abs() / v["hh_assets"]

    report["accounting_checks"] = [
        {"check": "Financial sector: total assets = sum of the 8 instrument categories",
         "checked": int(gap_a.notna().sum()), "passed": int((gap_a < 0.005).sum())},
        {"check": "Households: net worth = assets - liabilities",
         "checked": int(gap_b.notna().sum()), "passed": int((gap_b < 0.005).sum())},
    ]


# ── 5. Indicateurs ───────────────────────────────────────────────────────────
def build_indicators(v: pd.DataFrame) -> dict[str, pd.Series]:
    """v : une ligne par (pays, année), une colonne par série."""
    fin_total = v["fin_assets"]
    equity = v["fin_equity"].where(v["fin_equity"] > 0)  # levier sans sens si fonds propres <= 0
    return {
        "fin_size": v["fin_assets_gdp"],
        "fin_leverage": (v["fin_liab"] - equity) / equity * 100,
        "fin_growth": v["fin_liab_growth"],
        "hh_debt": v["hh_debt_gdp"],
        "nfc_debt": v["nfc_f3_gdp"] + v["nfc_f4_gdp"],
        "hh_net_worth": v["hh_networth_gdp"],
        "bank_share": (v["cb_assets"] + v["bank_assets"]) / fin_total * 100,
        "insurance_share": v["icpf_assets"] / fin_total * 100,
        "nonbank_share": (v["fund_assets"] + v["ofi_assets"]) / fin_total * 100,
        "hh_deposit_share": v["hh_deposits"] / v["hh_assets"] * 100,
    }


# Série principale de chaque indicateur : c'est son code qualité qui est repris
MAIN_SERIES = {
    "fin_size": "fin_assets_gdp", "fin_leverage": "fin_liab", "fin_growth": "fin_liab_growth",
    "hh_debt": "hh_debt_gdp", "nfc_debt": "nfc_f4_gdp", "hh_net_worth": "hh_networth_gdp",
    "bank_share": "bank_assets", "insurance_share": "icpf_assets", "nonbank_share": "fund_assets",
    "hh_deposit_share": "hh_deposits",
}


# ── 6. Valeurs atypiques : règle de l'écart interquartile (IQR) ─────────────
def flag_outliers(df: pd.DataFrame) -> pd.Series:
    """Atypique si la valeur sort de [Q1 - 3 x IQR ; Q3 + 3 x IQR] parmi les 27 pays la même année.
    (3 x IQR au lieu de 1,5 : on ne veut repérer que les cas vraiment extrêmes.)"""
    def outside(values: pd.Series) -> pd.Series:
        q1, q3 = values.quantile(0.25), values.quantile(0.75)
        iqr = q3 - q1
        return (values < q1 - 3 * iqr) | (values > q3 + 3 * iqr)

    countries = df["geo"] != "EU27_2020"
    result = pd.Series(False, index=df.index)
    result[countries] = df[countries].groupby(["indicator", "year"])["value"].transform(outside)
    return result


# ── Programme principal ─────────────────────────────────────────────────────
def main() -> None:
    report = {}

    wide, n_series = read_raw()
    report["series_in_file"] = n_series
    report["series_kept"] = len(wide)

    long = to_long(wide)
    report["cells_2005_2025"] = len(long)
    long = quality_checks(long, report)

    values = long.pivot_table(index=["geo", "year"], columns="series", values="value")
    flags = long.pivot_table(index=["geo", "year"], columns="series", values="flag", aggfunc="first").fillna("")
    accounting_checks(values, report)

    # Format long final : une ligne = un pays, une année, un indicateur
    frames = []
    for key, series in build_indicators(values).items():
        part = pd.DataFrame({"value": series, "flag": flags[MAIN_SERIES[key]]}).reset_index()
        part["indicator"] = key
        frames.append(part)
    df = pd.concat(frames, ignore_index=True).dropna(subset=["value"])
    df["value"] = df["value"].round(2)

    # Informations sur les pays
    df["is_aggregate"] = df["geo"] == "EU27_2020"
    df["country"] = df["geo"].map(lambda g: EU27[g][0] if g in EU27 else "EU-27 aggregate")
    df["iso3"] = df["geo"].map(lambda g: EU27[g][1] if g in EU27 else None)
    df["region"] = df["geo"].map(REGIONS)
    df["euro_area"] = df["geo"].isin(EURO_AREA)
    df["flag_label"] = df["flag"].map(lambda f: " + ".join(FLAGS.get(c, c) for c in f))
    df["outlier"] = flag_outliers(df)

    # Rapport qualité
    countries = df[~df["is_aggregate"]]
    report["rows"] = len(df)
    report["year_range"] = [int(df["year"].min()), int(df["year"].max())]
    report["flag_counts"] = countries["flag_label"].replace("", "no flag").value_counts().to_dict()
    report["outlier_count"] = int(countries["outlier"].sum())
    report["outliers"] = countries[countries["outlier"]].groupby("indicator")["geo"].unique().map(sorted).to_dict()
    coverage = countries.pivot_table(index="indicator", columns="year", values="geo", aggfunc="count")
    report["coverage"] = {k: {str(y): int(n) for y, n in row.items()} for k, row in coverage.iterrows()}

    columns = ["geo", "country", "iso3", "region", "euro_area", "is_aggregate", "year", "indicator",
               "value", "flag", "flag_label", "outlier"]
    df[columns].sort_values(["indicator", "geo", "year"]).to_csv(OUT_CSV, index=False)
    OUT_REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Séries lues : {n_series:,} | gardées : {len(wide):,}")
    print(f"Lignes propres : {len(df):,} | années {report['year_range']}")
    print(f"Manquants : {report['missing_values']} | doublons : {report['duplicates']} | "
          f"valeurs impossibles : {report['impossible_negative_values']}")
    for check in report["accounting_checks"]:
        print(f"Contrôle : {check['check']} -> {check['passed']}/{check['checked']}")
    print(f"Valeurs atypiques : {report['outlier_count']} -> {report['outliers']}")


if __name__ == "__main__":
    main()
