"""Data + design loading for the Legality Atlas.

All access to the curated dataset and the design tokens goes through here so the
rest of the app never touches the filesystem directly. Loads are cached with
``@st.cache_data`` / ``@st.cache_resource``.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "legality.csv"
CATALOG_PATH = ROOT / "data" / "catalog.csv"
DESIGN_PATH = ROOT / "config" / "design.toml"

REQUIRED_COLUMNS = {
    "country", "iso3", "region", "category", "substance",
    "use_type", "status", "notes", "source", "source_url", "as_of",
}


@st.cache_resource
def load_design() -> dict:
    """Return the design tokens (palette + status colours) from design.toml."""
    with DESIGN_PATH.open("rb") as f:
        return tomllib.load(f)


@st.cache_data
def load_legality() -> pd.DataFrame:
    """Load and validate the curated legality dataset."""
    df = pd.read_csv(DATA_PATH, dtype=str).fillna("")
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"legality.csv is missing columns: {sorted(missing)}")
    return df


@st.cache_data
def load_catalog() -> pd.DataFrame:
    """Load the broad substance catalog (~700+ substances from open drug DBs).

    Returns an empty frame (with the expected columns) if the file is missing,
    so the app degrades gracefully when the catalog hasn't been built yet.
    """
    cols = [
        "name", "aliases", "psychoactive_class", "chemical_class", "categories",
        "cas", "pubchem_cid", "coarse_legal_class", "legal_basis",
        "intl_control", "intl_match_term", "intl_match_basis", "confidence",
        "intl_source_url", "has_country_map",
        "tripsit_url", "pw_url", "wikipedia_url", "erowid_url", "pubchem_url",
    ]
    if not CATALOG_PATH.exists():
        return pd.DataFrame(columns=cols)
    return pd.read_csv(CATALOG_PATH, dtype=str).fillna("")


def filter_catalog(
    cat: pd.DataFrame,
    query: str = "",
    legal_classes: list[str] | None = None,
    psy_classes: list[str] | None = None,
) -> pd.DataFrame:
    """Search + filter the catalog by free text (name/aliases), legal class and
    psychoactive class."""
    out = cat
    if query:
        q = query.strip().lower()
        mask = (
            out["name"].str.lower().str.contains(q, regex=False)
            | out["aliases"].str.lower().str.contains(q, regex=False)
        )
        out = out[mask]
    if legal_classes:
        out = out[out["coarse_legal_class"].isin(legal_classes)]
    if psy_classes:
        out = out[out["psychoactive_class"].isin(psy_classes)]
    return out


def catalog_legal_classes(cat: pd.DataFrame) -> list[str]:
    return sorted(c for c in cat["coarse_legal_class"].unique() if c)


def catalog_psy_classes(cat: pd.DataFrame) -> list[str]:
    return sorted(c for c in cat["psychoactive_class"].unique() if c)


# Catalog name -> curated substance name (handles a few aliases).
_CURATED_ALIASES = {
    "marijuana": "cannabis",
    "weed": "cannabis",
    "acid": "lsd",
    "psilocybin mushrooms": "psilocybin",
    "magic mushrooms": "psilocybin",
    "mushrooms": "psilocybin",
    "ostarine": "sarms (ostarine)",
    "molly": "mdma",
    "ecstasy": "mdma",
}


def curated_substance_for(df: pd.DataFrame, name: str) -> str | None:
    """Return the curated ``substance`` matching a catalog name, else None."""
    target = _CURATED_ALIASES.get(name.strip().lower(), name.strip().lower())
    for s in df["substance"].unique():
        if s.strip().lower() == target:
            return s
    return None


def catalog_class_color(design: dict, legal_class: str) -> str:
    colors = design.get("catalog_class_colors", {})
    return colors.get(legal_class, design["palette"]["land_nodata"])


def status_order(design: dict) -> list[str]:
    """Canonical status ordering (legend order), from design.toml."""
    return list(design["status_colors"].keys())


def status_colors(design: dict) -> dict[str, str]:
    return dict(design["status_colors"])


def as_of(df: pd.DataFrame) -> str:
    """The dataset's 'as of' date (single snapshot date)."""
    vals = df["as_of"].unique()
    return vals[0] if len(vals) else "unknown"


# ----------------------------------------------------------------- selectors --

def categories(df: pd.DataFrame) -> list[str]:
    order = [
        "Cannabis", "Psychedelics", "Stimulants",
        "Nootropics", "Peptides", "Herbal", "Anabolics / SARMs",
    ]
    present = set(df["category"])
    return [c for c in order if c in present]


def substances_in(df: pd.DataFrame, category: str) -> list[str]:
    return sorted(df.loc[df["category"] == category, "substance"].unique())


def use_types(df: pd.DataFrame, substance: str) -> list[str]:
    """Use-types available for a substance (e.g. recreational/medical for cannabis)."""
    order = ["recreational", "medical", "general"]
    present = set(df.loc[df["substance"] == substance, "use_type"])
    return [u for u in order if u in present]


def slice_map(df: pd.DataFrame, substance: str, use_type: str) -> pd.DataFrame:
    """One row per country for the chosen substance + use_type."""
    return df[(df["substance"] == substance) & (df["use_type"] == use_type)].copy()


def summary_counts(map_df: pd.DataFrame, design: dict) -> dict[str, int]:
    """Count of countries per status for the current slice, in legend order."""
    counts = map_df["status"].value_counts().to_dict()
    return {s: int(counts.get(s, 0)) for s in status_order(design)}


def source_for(df: pd.DataFrame, substance: str, use_type: str) -> str:
    rows = df[(df["substance"] == substance) & (df["use_type"] == use_type)]
    if rows.empty:
        return ""
    return rows.iloc[0]["source_url"]


def country_detail(df: pd.DataFrame, iso3: str) -> pd.DataFrame:
    """Every substance row for one country, ordered by category then substance."""
    cat_rank = {c: i for i, c in enumerate(categories(df))}
    out = df[df["iso3"] == iso3].copy()
    out["_rank"] = out["category"].map(cat_rank).fillna(99)
    out = out.sort_values(["_rank", "substance", "use_type"]).drop(columns="_rank")
    return out


def country_options(df: pd.DataFrame) -> list[tuple[str, str]]:
    """(iso3, country) pairs sorted by country name."""
    pairs = df[["iso3", "country"]].drop_duplicates().sort_values("country")
    return list(pairs.itertuples(index=False, name=None))
