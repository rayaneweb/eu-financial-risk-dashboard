"""Téléchargement du jeu de données (un seul fichier).

Usage :
    python -m src.download

Jeu de données : « Financial balance sheets - annual data » (Eurostat, code nasa_10_f_bs), publié sur
le portail européen de données ouvertes :
    https://data.europa.eu/data/datasets/anss36kdyylqhmvb8qa2g?locale=en
Il est récupéré au format TSV compressé (≈ 17 Mo) via l'API de diffusion d'Eurostat et enregistré
tel quel dans data/raw/.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

CODE = "nasa_10_f_bs"
TITLE = "Financial balance sheets - annual data"
DATASET_PAGE = "https://data.europa.eu/data/datasets/anss36kdyylqhmvb8qa2g?locale=en"
API_URL = f"https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/{CODE}?format=TSV&compressed=true"
RAW_FILE = RAW / f"{CODE}.tsv.gz"


def download() -> Path:
    RAW.mkdir(parents=True, exist_ok=True)
    with requests.get(API_URL, stream=True, timeout=300) as r:
        r.raise_for_status()
        with RAW_FILE.open("wb") as fh:
            for block in r.iter_content(1 << 20):
                fh.write(block)
    meta = {
        "code": CODE,
        "title": TITLE,
        "dataset_page": DATASET_PAGE,
        "api_url": API_URL,
        "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "bytes": RAW_FILE.stat().st_size,
    }
    (RAW / "source.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{CODE}: {meta['bytes'] / 1e6:.1f} Mo -> {RAW_FILE}")
    return RAW_FILE


if __name__ == "__main__":
    download()
