"""Score composite de fragilité financière et simulation « what-if ».

Score (une année donnée) :
    1. Normalisation : chaque indicateur de risque devient un rang percentile parmi les 27 pays
       (0 = pays le plus sûr, 100 = pays le plus risqué). Pour le patrimoine net des ménages,
       l'ordre est inversé : un patrimoine faible est un risque.
    2. Score d'une famille = moyenne des rangs de ses indicateurs.
    3. Score final = moyenne pondérée des 3 familles. Poids égaux par défaut : c'est un choix de
       l'auteur, pas une vérité ; l'utilisateur peut les changer dans l'application.
"""

import pandas as pd

from src.indicators import BY_KEY, INDICATORS, PILLARS

DEFAULT_WEIGHTS = {pillar: 33 for pillar in PILLARS}
THRESHOLDS = {i.key: i.threshold for i in INDICATORS if i.threshold}  # dette ménages 55, entreprises 85


def country_table(df: pd.DataFrame, year: int) -> pd.DataFrame:
    """Une ligne par pays, une colonne par indicateur, pour une année."""
    rows = df[(~df["is_aggregate"]) & (df["year"] == year)]
    return rows.pivot_table(index="geo", columns="indicator", values="value")


def fragility_scores(df: pd.DataFrame, year: int, weights: dict) -> pd.DataFrame:
    table = country_table(df, year)
    out = pd.DataFrame(index=table.index)

    # 1 et 2. Rang percentile orienté (100 = plus risqué), moyenne par famille
    for pillar in PILLARS:
        ranks = [(table[i.key] * i.direction).rank(pct=True) * 100 for i in INDICATORS if i.pillar == pillar]
        out[pillar] = pd.concat(ranks, axis=1).mean(axis=1)

    # 3. Moyenne pondérée
    total_weight = sum(weights.values()) or 1
    out["score"] = sum(out[p] * weights[p] for p in PILLARS) / total_weight
    out["rank"] = out["score"].rank(ascending=False, method="min").astype(int)

    # Seuils d'alerte officiels dépassés (mesure absolue, indépendante des poids)
    breached = pd.DataFrame({k: table[k] > t for k, t in THRESHOLDS.items()})
    out["breaches"] = breached.sum(axis=1)
    out["breached"] = breached.apply(lambda row: ", ".join(BY_KEY[k].label for k in row[row].index), axis=1)
    return out


def rate_shock(df: pd.DataFrame, year: int, debt_key: str, rise_points: float, variable_share: float) -> pd.DataFrame:
    """SIMULATION : intérêts supplémentaires par an (en % du PIB) si les taux montent de `rise_points`
    et qu'une part `variable_share` de la dette est à taux variable.

        intérêts supplémentaires = dette (% du PIB) x part à taux variable x hausse des taux / 100
    """
    debt = country_table(df, year)[debt_key].dropna()
    extra = debt * variable_share * rise_points / 100
    return pd.DataFrame({"debt": debt, "extra_interest_pct_gdp": extra}).sort_values(
        "extra_interest_pct_gdp", ascending=False)
