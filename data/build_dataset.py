"""Build the curated drug/nootropic/peptide legality dataset (``legality.csv``).

This script is the single source of truth for the dataset; re-run it to
regenerate ``legality.csv`` after editing the specs below.

    python data/build_dataset.py

=============================== DATA PROVENANCE ===============================
The status values here are a HAND-CURATED SNAPSHOT assembled from general
knowledge of national drug law and organised around the structure of the public
reference articles linked per substance (the ``source_url`` column). They were
NOT scraped or individually verified against primary legal texts. Treat them as
an approximate starting point and verify against the linked source before
relying on any single value. This is information/education only, NOT legal
advice. Drug law changes frequently and often varies sub-nationally (e.g. by US
state or Australian state/territory).
==============================================================================

Status vocabulary (drives the map colours):
    Legal                    - permitted for the given use_type
    Decriminalized           - illegal but personal use is treated as an
                               administrative, not criminal, matter
    Medical/therapeutic only - lawful only via a medical / supervised channel
    Prescription only        - lawful only with a doctor's prescription
    Unregulated/grey-market  - not an approved medicine and not clearly
                               prohibited; sold as a "research"/supplement item
    Illegal                  - prohibited
Each substance has its own ``default_status`` for countries not explicitly
listed (chosen to reflect that substance's global regulatory norm). Countries
absent from COUNTRIES entirely render as "No data" (grey) on the map.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

AS_OF = "2026-06"

# (iso3, display name, region)
COUNTRIES: list[tuple[str, str, str]] = [
    # North & Central America
    ("USA", "United States", "Americas"),
    ("CAN", "Canada", "Americas"),
    ("MEX", "Mexico", "Americas"),
    # South America
    ("BRA", "Brazil", "Americas"),
    ("ARG", "Argentina", "Americas"),
    ("COL", "Colombia", "Americas"),
    ("URY", "Uruguay", "Americas"),
    ("CHL", "Chile", "Americas"),
    ("PER", "Peru", "Americas"),
    ("BOL", "Bolivia", "Americas"),
    ("ECU", "Ecuador", "Americas"),
    # Europe
    ("GBR", "United Kingdom", "Europe"),
    ("FRA", "France", "Europe"),
    ("DEU", "Germany", "Europe"),
    ("ESP", "Spain", "Europe"),
    ("PRT", "Portugal", "Europe"),
    ("ITA", "Italy", "Europe"),
    ("NLD", "Netherlands", "Europe"),
    ("BEL", "Belgium", "Europe"),
    ("CHE", "Switzerland", "Europe"),
    ("AUT", "Austria", "Europe"),
    ("SWE", "Sweden", "Europe"),
    ("NOR", "Norway", "Europe"),
    ("DNK", "Denmark", "Europe"),
    ("FIN", "Finland", "Europe"),
    ("ISL", "Iceland", "Europe"),
    ("IRL", "Ireland", "Europe"),
    ("POL", "Poland", "Europe"),
    ("CZE", "Czechia", "Europe"),
    ("GRC", "Greece", "Europe"),
    ("ROU", "Romania", "Europe"),
    ("HUN", "Hungary", "Europe"),
    ("RUS", "Russia", "Europe"),
    ("UKR", "Ukraine", "Europe"),
    # Africa
    ("ZAF", "South Africa", "Africa"),
    ("MAR", "Morocco", "Africa"),
    ("NGA", "Nigeria", "Africa"),
    ("EGY", "Egypt", "Africa"),
    ("KEN", "Kenya", "Africa"),
    ("GHA", "Ghana", "Africa"),
    # Middle East
    ("ISR", "Israel", "Middle East"),
    ("TUR", "Turkey", "Middle East"),
    ("SAU", "Saudi Arabia", "Middle East"),
    ("IRN", "Iran", "Middle East"),
    ("ARE", "United Arab Emirates", "Middle East"),
    # Asia
    ("IND", "India", "Asia"),
    ("CHN", "China", "Asia"),
    ("JPN", "Japan", "Asia"),
    ("KOR", "South Korea", "Asia"),
    ("THA", "Thailand", "Asia"),
    ("IDN", "Indonesia", "Asia"),
    ("PHL", "Philippines", "Asia"),
    ("VNM", "Vietnam", "Asia"),
    ("SGP", "Singapore", "Asia"),
    ("MYS", "Malaysia", "Asia"),
    ("PAK", "Pakistan", "Asia"),
    ("AFG", "Afghanistan", "Asia"),
    ("KAZ", "Kazakhstan", "Asia"),
    # Oceania
    ("AUS", "Australia", "Oceania"),
    ("NZL", "New Zealand", "Oceania"),
]


@dataclass
class Substance:
    name: str
    category: str
    use_type: str
    source_url: str
    default_status: str
    overrides: dict[str, str] = field(default_factory=dict)
    notes: dict[str, str] = field(default_factory=dict)  # iso3 -> note


SUBSTANCES: list[Substance] = [
    # ---------------------------------------------------------------- Cannabis
    Substance(
        name="Cannabis",
        category="Cannabis",
        use_type="recreational",
        source_url="https://en.wikipedia.org/wiki/Legality_of_cannabis",
        default_status="Illegal",
        overrides={
            "CAN": "Legal", "URY": "Legal", "DEU": "Legal",
            "USA": "Decriminalized", "MEX": "Decriminalized", "ESP": "Decriminalized",
            "PRT": "Decriminalized", "NLD": "Decriminalized", "CHE": "Decriminalized",
            "CZE": "Decriminalized", "ITA": "Decriminalized", "BEL": "Decriminalized",
            "AUT": "Decriminalized", "ZAF": "Decriminalized", "ARG": "Decriminalized",
            "COL": "Decriminalized", "CHL": "Decriminalized", "PER": "Decriminalized",
            "BRA": "Decriminalized", "ISR": "Decriminalized", "AUS": "Decriminalized",
            "GBR": "Medical/therapeutic only", "THA": "Medical/therapeutic only",
            "NOR": "Medical/therapeutic only", "DNK": "Medical/therapeutic only",
            "FIN": "Medical/therapeutic only", "POL": "Medical/therapeutic only",
            "GRC": "Medical/therapeutic only", "ROU": "Medical/therapeutic only",
            "IRL": "Medical/therapeutic only", "NZL": "Medical/therapeutic only",
        },
        notes={
            "USA": "Legal recreationally in many states; illegal at the federal level.",
            "AUS": "Legal for personal use in the ACT; criminal or decriminalized elsewhere.",
            "THA": "Decriminalized in 2022, then re-tightened toward medical-only from 2024-25.",
            "NLD": "Sale tolerated in licensed coffeeshops under a non-prosecution policy.",
            "PRT": "All drugs decriminalized for personal use since 2001.",
            "ZAF": "Private adult use and cultivation legal per 2018 Constitutional Court ruling.",
        },
    ),
    Substance(
        name="Cannabis",
        category="Cannabis",
        use_type="medical",
        source_url="https://en.wikipedia.org/wiki/Medical_cannabis",
        default_status="Illegal",
        overrides={
            iso: "Legal"
            for iso in [
                "CAN", "USA", "DEU", "GBR", "NLD", "ESP", "PRT", "ITA", "CHE", "AUT",
                "POL", "CZE", "GRC", "NOR", "DNK", "FIN", "IRL", "ROU", "AUS", "NZL",
                "ISR", "ZAF", "THA", "ARG", "BRA", "COL", "CHL", "PER", "MEX", "URY",
                "FRA", "KOR",
            ]
        },
    ),
    # ------------------------------------------------------------- Psychedelics
    Substance(
        name="Psilocybin",
        category="Psychedelics",
        use_type="recreational",
        source_url="https://en.wikipedia.org/wiki/Legal_status_of_psilocybin_mushrooms",
        default_status="Illegal",
        overrides={
            "NLD": "Legal",
            "AUS": "Medical/therapeutic only", "USA": "Medical/therapeutic only",
            "CAN": "Medical/therapeutic only", "CHE": "Medical/therapeutic only",
            "PRT": "Decriminalized", "BRA": "Decriminalized", "MEX": "Decriminalized",
        },
        notes={
            "NLD": "Mushrooms banned, but psilocybin-containing truffles are sold legally.",
            "USA": "Supervised therapeutic use in Oregon and Colorado; decriminalized in several cities.",
            "AUS": "Authorised psychiatrists may prescribe for treatment-resistant depression (2023).",
        },
    ),
    Substance(
        name="LSD",
        category="Psychedelics",
        use_type="recreational",
        source_url="https://en.wikipedia.org/wiki/LSD",
        default_status="Illegal",
        overrides={"CHE": "Medical/therapeutic only", "PRT": "Decriminalized"},
        notes={"CHE": "Limited compassionate-use authorisations for assisted therapy."},
    ),
    Substance(
        name="MDMA",
        category="Psychedelics",
        use_type="recreational",
        source_url="https://en.wikipedia.org/wiki/MDMA",
        default_status="Illegal",
        overrides={
            "AUS": "Medical/therapeutic only", "CHE": "Medical/therapeutic only",
            "PRT": "Decriminalized",
        },
        notes={"AUS": "Authorised psychiatrists may prescribe for PTSD (2023)."},
    ),
    # --------------------------------------------------------------- Stimulants
    Substance(
        name="Cocaine",
        category="Stimulants",
        use_type="recreational",
        source_url="https://en.wikipedia.org/wiki/Cocaine",
        default_status="Illegal",
        overrides={"PRT": "Decriminalized"},
        notes={
            "BOL": "Cocaine illegal; traditional coca-leaf chewing is legal and protected.",
            "PER": "Cocaine illegal; traditional coca-leaf use is legal.",
        },
    ),
    # --------------------------------------------------------------- Nootropics
    Substance(
        name="Modafinil",
        category="Nootropics",
        use_type="general",
        source_url="https://en.wikipedia.org/wiki/Modafinil",
        default_status="Prescription only",
        overrides={"IND": "Unregulated/grey-market", "RUS": "Illegal"},
        notes={
            "USA": "US Schedule IV: lawful only with a prescription.",
            "IND": "Prescription drug, but widely sold without one in practice.",
            "RUS": "Modafinil is a banned substance in Russia.",
        },
    ),
    Substance(
        name="Phenibut",
        category="Nootropics",
        use_type="general",
        source_url="https://en.wikipedia.org/wiki/Phenibut",
        default_status="Unregulated/grey-market",
        overrides={"AUS": "Prescription only", "RUS": "Prescription only"},
        notes={
            "AUS": "Schedule 4 (prescription only) since 2018.",
            "RUS": "Sold as a licensed medicine.",
            "USA": "Not approved as a drug or dietary supplement; sold online in a grey market.",
        },
    ),
    Substance(
        name="Piracetam",
        category="Nootropics",
        use_type="general",
        source_url="https://en.wikipedia.org/wiki/Piracetam",
        default_status="Unregulated/grey-market",
        overrides={
            iso: "Prescription only"
            for iso in [
                "FRA", "DEU", "ESP", "ITA", "GBR", "PRT", "BEL", "AUT", "POL", "CZE",
                "GRC", "ROU", "HUN", "NLD", "DNK", "NOR", "FIN", "SWE", "IRL", "ISL",
            ]
        },
        notes={
            "USA": "Not FDA-approved; not a lawful dietary-supplement ingredient, sold in a grey market.",
            "FRA": "Licensed prescription medicine across much of the EU.",
        },
    ),
    # ----------------------------------------------------------------- Peptides
    Substance(
        name="BPC-157",
        category="Peptides",
        use_type="general",
        source_url="https://en.wikipedia.org/wiki/BPC-157",
        default_status="Unregulated/grey-market",
        overrides={},
        notes={
            "USA": "Not an approved drug; FDA moved to bar it from compounding (2023). Banned by WADA in sport.",
        },
    ),
    Substance(
        name="Melanotan II",
        category="Peptides",
        use_type="general",
        source_url="https://en.wikipedia.org/wiki/Melanotan_II",
        default_status="Unregulated/grey-market",
        overrides={"GBR": "Illegal", "AUS": "Illegal"},
        notes={
            "GBR": "Illegal to sell for human use; sold illicitly.",
            "AUS": "Prohibited; supply for human use is illegal.",
            "USA": "Not approved; sold illicitly as a 'research chemical'.",
        },
    ),
    # ------------------------------------------------------------------- Herbal
    Substance(
        name="Kratom",
        category="Herbal",
        use_type="general",
        source_url="https://en.wikipedia.org/wiki/Kratom",
        default_status="Legal",
        overrides={
            iso: "Illegal"
            for iso in [
                "AUS", "MYS", "SGP", "KOR", "JPN", "FIN", "DNK", "SWE", "POL",
                "RUS", "ISR", "ARE", "SAU", "VNM",
            ]
        },
        notes={
            "USA": "Legal federally; banned in a handful of states and cities.",
            "THA": "Re-legalised in 2021 after decades of prohibition.",
        },
    ),
    Substance(
        name="Kava",
        category="Herbal",
        use_type="general",
        source_url="https://en.wikipedia.org/wiki/Kava",
        default_status="Legal",
        overrides={"POL": "Illegal"},
        notes={
            "AUS": "Personal import allowed in limited quantities; commercial controls apply.",
        },
    ),
    # -------------------------------------------------------- Anabolics / SARMs
    Substance(
        name="Anabolic steroids",
        category="Anabolics / SARMs",
        use_type="general",
        source_url="https://en.wikipedia.org/wiki/Anabolic_steroid",
        default_status="Prescription only",
        overrides={
            "MEX": "Unregulated/grey-market", "THA": "Unregulated/grey-market",
            "IND": "Unregulated/grey-market", "PAK": "Unregulated/grey-market",
        },
        notes={
            "USA": "US Schedule III: prescription only; non-medical possession is a crime.",
            "MEX": "Many anabolic steroids are sold over the counter in pharmacies.",
        },
    ),
    Substance(
        name="SARMs (Ostarine)",
        category="Anabolics / SARMs",
        use_type="general",
        source_url="https://en.wikipedia.org/wiki/Selective_androgen_receptor_modulator",
        default_status="Unregulated/grey-market",
        overrides={"AUS": "Prescription only"},
        notes={
            "USA": "Not approved for human use; sold as 'research chemicals'. Banned by WADA in sport.",
            "AUS": "Schedule 4 (prescription only).",
        },
    ),
]


def build_rows() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for sub in SUBSTANCES:
        for iso3, name, region in COUNTRIES:
            status = sub.overrides.get(iso3, sub.default_status)
            rows.append(
                {
                    "country": name,
                    "iso3": iso3,
                    "region": region,
                    "category": sub.category,
                    "substance": sub.name,
                    "use_type": sub.use_type,
                    "status": status,
                    "notes": sub.notes.get(iso3, ""),
                    "source": "Curated snapshot; verify against source_url",
                    "source_url": sub.source_url,
                    "as_of": AS_OF,
                }
            )
    return rows


def main() -> None:
    rows = build_rows()
    out = Path(__file__).resolve().parent / "legality.csv"
    fields = [
        "country", "iso3", "region", "category", "substance",
        "use_type", "status", "notes", "source", "source_url", "as_of",
    ]
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows ({len(SUBSTANCES)} substances x {len(COUNTRIES)} countries) -> {out}")


if __name__ == "__main__":
    main()
