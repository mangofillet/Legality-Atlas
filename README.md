# Legality Atlas

![Legality Atlas — legal status of substances by country](docs/hero.png)

A clean, technical **Streamlit dashboard** mapping the legal status of drugs,
psychedelics, nootropics, peptides and related substances **by country**.

Toggle between **categories / substances**, **countries**, and **legal
statuses**, and see results on an interactive world choropleth.

![status: legal · decriminalized · medical-only · prescription-only · grey-market · illegal](https://img.shields.io/badge/statuses-6-00cfcf)

## ⚠️ Disclaimer

The data is a **curated, approximate snapshot** for information and education
only. It is **not legal advice**. Drug law changes frequently and often varies
sub-nationally (e.g. by US state or Australian state/territory), which a single
country colour cannot capture. **Always verify against the linked source.**

## Two data tiers

**1. Curated per-country legality** (Map · Country detail · Data table) — a
hand-curated set of 14 headline substances across ~60 countries, fully sourced
per row. Small but accurate.

**2. Substance catalog** (Catalog tab) — **~710 substances** merged from the open
[TripSit](https://tripsit.me) + [PsychonautWiki](https://psychonautwiki.org)
databases. **Click any substance** for its legality map, in three tiers:

- **Curated** → full per-country choropleth (the 14 headline substances).
- **Internationally controlled** → ~125 substances matched to the **UN 1961 /
  1971 drug-control conventions** (harvested from the convention schedules):
  controlled across all 180+ signatory countries — a real, citable status with
  the convention linked.
- **Class-level estimate** → everything else gets a coarse class label, clearly
  marked *not* country-specific.

**Certainty layer.** Each substance is resolved against **PubChem** to pin its
chemical identity (**CAS + CID**) and harvest formal-name synonyms. UN-schedule
matching runs over name + aliases + synonyms (so MDMA, GHB, DOB… are caught by
their formal names), and every match records the **exact matched term**, **how**
(name/alias/synonym) and a **confidence** level. ~143 substances are matched to
the conventions; ~150 total link to a real legality map.

Every substance also shows **source-discovery links** (Wikipedia legal-status,
PsychonautWiki, TripSit, Erowid, PubChem) to verify and dig deeper. PubChem
results are cached in `data/pubchem_cache.json`.

## Features

- **World map** coloured by legal status of the selected substance.
- **Sidebar toggles:** category → substance, use-type (recreational/medical for
  cannabis), status highlighting, and per-country detail.
- **Curated substances:** Cannabis, Psilocybin, LSD, MDMA, Cocaine, Modafinil,
  Phenibut, Piracetam, BPC-157, Melanotan II, Kratom, Kava, Anabolic steroids,
  SARMs — across ~60 countries.
- **Catalog tab:** searchable/filterable table of ~710 substances (by name,
  legal class, psychoactive class) with TripSit/PsychonautWiki links.
- **Country detail** breakdown with notes and a **source link per claim**.
- **Data table** + **catalog** CSV downloads.

## Status vocabulary

| Status | Meaning |
| --- | --- |
| Legal | Permitted for the selected use type |
| Decriminalized | Illegal, but personal use is administrative not criminal |
| Medical/therapeutic only | Lawful only via a medical/supervised channel |
| Prescription only | Lawful only with a doctor's prescription |
| Unregulated/grey-market | Not approved, not clearly prohibited |
| Illegal | Prohibited |
| No data | Country not in the curated dataset |

## Run

```bash
# with uv (recommended)
uv sync
uv run streamlit run app.py

# or with pip
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501.

## Data & sourcing

The dataset is a **hand-curated snapshot** assembled from general knowledge of
national drug law, organised around the structure of the public reference
articles linked per substance (the `source_url` column). Values were **not
scraped or individually verified against primary legal texts**.

The curated per-country data lives in `data/build_dataset.py` — edit the
per-substance dicts and re-run to regenerate `legality.csv`:

```bash
python data/build_dataset.py
```

The broad catalog is fetched from the TripSit + PsychonautWiki APIs and written
to `data/catalog.csv` (run-time stays offline; rebuild when you want fresh data):

```bash
python data/build_catalog.py
```

## Layout

```
drug-legality-atlas/
├── app.py                  # Streamlit UI (sidebar toggles, tabs, map, detail)
├── src/
│   ├── data_loader.py      # cached data + design loading, selectors
│   └── graphs.py           # Plotly choropleth + status bar (no Streamlit calls)
├── data/
│   ├── build_dataset.py    # curated per-country values (source of truth)
│   ├── legality.csv        # generated curated dataset
│   ├── build_catalog.py    # fetch+merge TripSit + PsychonautWiki
│   └── catalog.csv         # generated ~710-substance catalog
├── config/design.toml      # palette + status colours (shared by map & CSS)
└── .streamlit/config.toml  # dark Streamlit theme
```

---

*Built with assistance from [Claude Code](https://claude.com/claude-code).*
