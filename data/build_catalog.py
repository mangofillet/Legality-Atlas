"""Build the broad substance CATALOG (``catalog.csv``) from open drug databases.

Fetches and merges two public, no-key datasets:
  * TripSit factsheets   - https://tripsit.me/api/tripsit/getalldrugs  (~550 drugs)
  * PsychonautWiki API   - https://api.psychonautwiki.org  (GraphQL, ~370 substances)

    python data/build_catalog.py

This produces a browsable catalog of ~900 substances with drug class, aliases
and source links. NEITHER source carries per-country legality, so we attach only
a COARSE legal class derived from drug class via a transparent, documented
heuristic (see classify_legal()). It is explicitly approximate; the accurate,
per-country data lives in the separate curated ``legality.csv`` for a small set
of headline substances.

Run-time stays offline: this script writes a static CSV that the app reads.
"""

from __future__ import annotations

import csv
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "catalog.csv"

TRIPSIT_URL = "https://tripsit.me/api/tripsit/getalldrugs"
PW_URL = "https://api.psychonautwiki.org/"
PW_QUERY = '{ substances(limit: 2000) { name url class { chemical psychoactive } } }'

# UN drug-control conventions — substances scheduled here are controlled in all
# state parties (180+ countries), giving a real, citable per-country status.
WIKI_API = "https://en.wikipedia.org/w/api.php"
CONVENTIONS = {
    "UN 1971 (Psychotropic)": (
        "Convention_on_Psychotropic_Substances",
        "https://en.wikipedia.org/wiki/Convention_on_Psychotropic_Substances",
    ),
    "UN 1961 (Narcotic)": (
        "Single_Convention_on_Narcotic_Drugs",
        "https://en.wikipedia.org/wiki/Single_Convention_on_Narcotic_Drugs",
    ),
}
# Class/category wikilinks to ignore when harvesting scheduled substances.
_NON_SUBSTANCE = {
    "psychedelic", "substituted phenethylamine", "substituted tryptamine",
    "substituted amphetamine", "lysergamides", "entactogen", "barbiturate",
    "benzodiazepine", "agonist–antagonist", "agonist-antagonist", "stimulant",
    "depressant", "opioid", "cathinone", "amphetamine-type stimulants",
    "arylcyclohexylamine", "phenethylamine", "tryptamine",
}

# Substances that ALSO have a detailed per-country map in legality.csv.
HAS_MAP = {
    "cannabis", "psilocybin", "lsd", "mdma", "cocaine", "modafinil",
    "phenibut", "piracetam", "bpc-157", "melanotan ii", "kratom", "kava",
    "anabolic steroids", "sarms", "sarms (ostarine)", "ostarine",
}

# Explicit per-name overrides (normalised name -> (legal_class, basis)).
NAME_OVERRIDES: dict[str, tuple[str, str]] = {
    "caffeine": ("Supplement / OTC", "Food/dietary ingredient; legal almost everywhere."),
    "theanine": ("Supplement / OTC", "Dietary supplement."),
    "l-theanine": ("Supplement / OTC", "Dietary supplement."),
    "creatine": ("Supplement / OTC", "Dietary supplement."),
    "taurine": ("Supplement / OTC", "Food/dietary ingredient."),
    "choline": ("Supplement / OTC", "Dietary supplement."),
    "alpha-gpc": ("Supplement / OTC", "Dietary supplement / nootropic."),
    "nicotine": ("Legal / age-restricted", "Regulated tobacco/vape product."),
    "tobacco": ("Legal / age-restricted", "Regulated tobacco product."),
    "alcohol": ("Legal / age-restricted", "Regulated as alcohol."),
    "ethanol": ("Legal / age-restricted", "Regulated as alcohol."),
}


def fetch_tripsit() -> dict:
    req = urllib.request.Request(TRIPSIT_URL, headers={"User-Agent": "legality-atlas/0.1"})
    with urllib.request.urlopen(req, timeout=40) as r:
        payload = json.load(r)
    data = payload["data"]
    return data[0] if isinstance(data, list) else data


def fetch_pw() -> list[dict]:
    body = json.dumps({"query": PW_QUERY}).encode()
    req = urllib.request.Request(
        PW_URL, data=body,
        headers={"Content-Type": "application/json", "User-Agent": "legality-atlas/0.1"},
    )
    with urllib.request.urlopen(req, timeout=40) as r:
        payload = json.load(r)
    return payload.get("data", {}).get("substances") or []


def norm(name: str) -> str:
    return name.strip().lower()


def fetch_un_schedules() -> dict[str, str]:
    """Return {normalised substance name -> 'Convention Schedule N'} for every
    substance scheduled under the UN 1961 + 1971 conventions, harvested from the
    Wikipedia convention articles' schedule sections."""
    import re
    out: dict[str, str] = {}
    for conv, (page, _url) in CONVENTIONS.items():
        params = {
            "action": "parse", "page": page, "prop": "wikitext",
            "format": "json", "redirects": "1",
        }
        url = WIKI_API + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "legality-atlas/0.1"})
        with urllib.request.urlopen(req, timeout=40) as r:
            wt = json.load(r)["parse"]["wikitext"]["*"]
        parts = re.split(r"\n==+\s*(Schedule (?:I|II|III|IV))\s*==+", wt)
        for i in range(1, len(parts), 2):
            schedule = parts[i]
            body = parts[i + 1] if i + 1 < len(parts) else ""
            # Stop at the next top-level section if any leaked in.
            body = re.split(r"\n==[^=]", body)[0]
            # Only accept a wikilink when it is the FIRST token right after a
            # bullet (``* [[name]]`` / ``** [[name]]``). This is how the actual
            # scheduled-substance enumerations are written, and it excludes the
            # prose "principal features" bullets whose mid-sentence links would
            # otherwise leak in (e.g. alcohol, international trade).
            excluded = False    # inside a "=== Not scheduled / not controlled ===" subsection
            exclude_list = False  # bullets following an "...excluded:" prose cue
            for line in body.split("\n"):
                head = re.match(r"===+\s*(.*?)\s*===+", line)
                if head:
                    title = head.group(1).lower()
                    excluded = any(
                        p in title for p in
                        ("not scheduled", "not controlled", "uncontrolled",
                         "formerly", "exempt", "unscheduled", "considered")
                    )
                    exclude_list = False
                    continue
                m = re.match(r"\*+\s*\[\[([^\]|#]+)", line)
                if not m:
                    # A non-bullet prose line: does it introduce an exclusion list
                    # (e.g. "Isomers specifically excluded:")? Carry that state to
                    # the bullets that immediately follow; otherwise clear it.
                    exclude_list = bool(re.search(r"exclud|exempt", line, re.I))
                    continue
                if excluded or exclude_list:
                    continue
                name = m.group(1).strip()
                n = norm(name)
                if not n or n in _NON_SUBSTANCE:
                    continue
                if any(p in n for p in ("file:", "image:", "category:", "wikt", "s:")):
                    continue
                out.setdefault(n, f"{conv} {schedule}")
        print(f"  {conv}: harvested, running total {len(out)} scheduled names")
    return out


CACHE_PATH = Path(__file__).resolve().parent / "pubchem_cache.json"
PUBCHEM_SYN = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{}/synonyms/JSON"
_CAS_RE = re.compile(r"^\d{2,7}-\d{2}-\d$")


def _load_cache() -> dict:
    if CACHE_PATH.exists():
        try:
            return json.loads(CACHE_PATH.read_text())
        except Exception:
            return {}
    return {}


def _save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache))


def pubchem_lookup(name: str, cache: dict) -> dict:
    """Resolve a substance name to PubChem identity: CID, CAS number and the full
    synonym list (which includes the formal chemical names the UN schedules use).
    Cached on disk so re-runs are fast and PubChem isn't re-hammered. Failures
    (unresolvable street names, mixtures) degrade gracefully to an empty record.
    """
    key = name.strip().lower()
    if key in cache:
        return cache[key]
    rec = {"cid": None, "cas": "", "synonyms": []}
    try:
        url = PUBCHEM_SYN.format(urllib.parse.quote(name))
        req = urllib.request.Request(url, headers={"User-Agent": "legality-atlas/0.1"})
        with urllib.request.urlopen(req, timeout=15) as r:
            info = json.load(r)["InformationList"]["Information"][0]
        syns = info.get("Synonym", []) or []
        rec = {
            "cid": info.get("CID"),
            "cas": next((s for s in syns if _CAS_RE.match(s)), ""),
            "synonyms": syns[:80],
        }
    except Exception:
        pass
    cache[key] = rec
    time.sleep(0.2)  # be polite to PubChem (~5 req/s)
    return rec


def discovery_links(name: str, pw_url: str, tripsit_url: str) -> dict[str, str]:
    """Source-discovery URLs to help verify a substance's legality."""
    q = urllib.parse.quote(name)
    return {
        "tripsit_url": tripsit_url,
        "pw_url": pw_url or f"https://psychonautwiki.org/wiki/{name.replace(' ', '_')}",
        "wikipedia_url": f"https://en.wikipedia.org/w/index.php?search={urllib.parse.quote('legal status of ' + name)}",
        "erowid_url": f"https://www.erowid.org/search.php?q={q}",
    }


def classify_legal(tags: set[str], has_map: bool, name: str,
                   intl: str = "") -> tuple[str, str]:
    """Coarse legal class from a substance's drug-class tags.

    Order matters (first match wins). This is a transparent heuristic by drug
    CLASS, not a verified legal determination. The 'basis' string records why.
    International scheduling (``intl``), when present, is authoritative and wins.
    """
    if has_map:
        return ("Varies — see country map", "Detailed per-country data available in this app.")
    if intl:
        return ("Internationally controlled",
                f"Scheduled under {intl} — controlled in all 180+ signatory countries.")
    if name in NAME_OVERRIDES:
        return NAME_OVERRIDES[name]

    def has(*xs: str) -> bool:
        return any(x in tags for x in xs)

    if has("benzodiazepine", "benzodiazepines"):
        return ("Prescription / controlled medicine",
                "Benzodiazepine — scheduled (UN 1971) and prescription-only in most countries.")
    if has("research chemical", "researchchemical", "research-chemical", "tentative"):
        return ("Research chemical (often unscheduled)",
                "Novel/'research chemical' — often not individually scheduled; analogue laws may apply.")
    if has("opioid", "opioids"):
        return ("Controlled / illegal in most countries",
                "Opioid — controlled under the UN 1961 Convention in most countries.")
    if has("psychedelic", "dissociative", "empathogen", "deliriant"):
        cls = next(t for t in ("psychedelic", "dissociative", "empathogen", "deliriant") if t in tags)
        return ("Controlled / illegal in most countries",
                f"{cls.capitalize()} — controlled under the UN 1971 Convention in most countries.")
    if has("cannabinoid", "cannabinoids"):
        return ("Controlled / illegal in most countries",
                "Cannabinoid — commonly controlled; status varies (see cannabis map).")
    if has("stimulant"):
        return ("Often controlled (varies)",
                "Stimulant — many are scheduled (UN 1971); some (e.g. caffeine) are not.")
    if has("nootropic", "supplement"):
        return ("Supplement / often unregulated",
                "Marketed as nootropic/supplement — regulation varies; often not an approved drug.")
    if has("depressant"):
        return ("Varies / see source",
                "Depressant — class spans legal, prescription and controlled substances.")
    return ("Varies / see source", "Not classifiable from drug class alone; check the source.")


def build_rows() -> list[dict[str, str]]:
    tripsit = fetch_tripsit()
    pw = fetch_pw()
    print(f"fetched: tripsit={len(tripsit)} pw={len(pw)}")
    schedules = fetch_un_schedules()
    print(f"UN-scheduled substance names: {len(schedules)}")

    merged: dict[str, dict] = {}  # normalised name -> record

    # --- TripSit ---
    for key, entry in tripsit.items():
        name = entry.get("pretty_name") or entry.get("name") or key
        n = norm(name)
        cats = [c.lower() for c in (entry.get("categories") or [])]
        aliases = entry.get("aliases") or entry.get("properties", {}).get("aliases") or []
        if isinstance(aliases, str):
            aliases = [a.strip() for a in aliases.split(",")]
        merged[n] = {
            "name": name,
            "aliases": "; ".join(sorted({a for a in aliases if a})),
            "psychoactive_class": "",
            "chemical_class": "",
            "categories": ", ".join(sorted(set(cats))),
            "_tags": set(cats),
            "tripsit_url": f"https://drugs.tripsit.me/{key}",
            "pw_url": "",
        }

    # --- PsychonautWiki (merge or add) ---
    for s in pw:
        name = s.get("name") or ""
        if not name:
            continue
        n = norm(name)
        cls = s.get("class") or {}
        psy = cls.get("psychoactive") or []
        chem = cls.get("chemical") or []
        psy = [p for p in psy if p]
        chem = [c for c in chem if c]
        url = s.get("url") or f"https://psychonautwiki.org/wiki/{name.replace(' ', '_')}"
        if n in merged:
            rec = merged[n]
            rec["psychoactive_class"] = ", ".join(psy)
            rec["chemical_class"] = ", ".join(chem)
            rec["pw_url"] = url
            rec["_tags"].update(p.lower() for p in psy)
        else:
            merged[n] = {
                "name": name,
                "aliases": "",
                "psychoactive_class": ", ".join(psy),
                "chemical_class": ", ".join(chem),
                "categories": "",
                "_tags": {p.lower() for p in psy},
                "tripsit_url": "",
                "pw_url": url,
            }

    def lookup_intl(name: str, aliases: list[str], synonyms: list[str]):
        """Match a substance to UN scheduling by primary name, then alias, then
        PubChem synonym. Returns (schedule, matched_term, match_basis)."""
        for basis, terms in (
            ("name", [name]),
            ("alias", aliases),
            ("synonym (PubChem)", synonyms),
        ):
            for t in terms:
                if norm(t) in schedules:
                    return schedules[norm(t)], t, basis
        return "", "", ""

    cache = _load_cache()
    print(f"enriching {len(merged)} substances via PubChem (cache: {len(cache)} hits)...")
    rows: list[dict[str, str]] = []
    intl_hits = 0
    for idx, (n, rec) in enumerate(sorted(merged.items()), 1):
        has_map = n in HAS_MAP
        aliases = [a for a in rec["aliases"].split(";") if a.strip()]
        pc = pubchem_lookup(rec["name"], cache)
        intl, matched_term, match_basis = lookup_intl(rec["name"], aliases, pc["synonyms"])
        if intl:
            intl_hits += 1
        # Confidence: international scheduling is authoritative. A match on the
        # primary name or a formal PubChem synonym is high confidence; a match on
        # only a colloquial alias is medium.
        if has_map:
            confidence = "curated (per-country)"
        elif intl:
            confidence = "high" if match_basis in ("name", "synonym (PubChem)") else "medium"
        else:
            confidence = "class-level estimate"
        legal_class, basis = classify_legal(rec["_tags"], has_map, n, intl)
        conv_url = ""
        if intl:
            for conv, (_pg, url) in CONVENTIONS.items():
                if intl.startswith(conv):
                    conv_url = url
                    break
        links = discovery_links(rec["name"], rec["pw_url"], rec["tripsit_url"])
        pubchem_url = (f"https://pubchem.ncbi.nlm.nih.gov/compound/{pc['cid']}"
                       if pc["cid"] else "")
        rows.append({
            "name": rec["name"],
            "aliases": rec["aliases"],
            "psychoactive_class": rec["psychoactive_class"],
            "chemical_class": rec["chemical_class"],
            "categories": rec["categories"],
            "cas": pc["cas"],
            "pubchem_cid": str(pc["cid"] or ""),
            "coarse_legal_class": legal_class,
            "legal_basis": basis,
            "intl_control": intl,
            "intl_match_term": matched_term,
            "intl_match_basis": match_basis,
            "confidence": confidence,
            "intl_source_url": conv_url,
            "has_country_map": "yes" if has_map else "",
            "tripsit_url": links["tripsit_url"],
            "pw_url": links["pw_url"],
            "wikipedia_url": links["wikipedia_url"],
            "erowid_url": links["erowid_url"],
            "pubchem_url": pubchem_url,
        })
        if idx % 50 == 0:
            _save_cache(cache)
            print(f"  ...{idx}/{len(merged)} enriched")
    _save_cache(cache)
    print(f"matched to UN scheduling: {intl_hits} catalog substances")
    return rows


def main() -> None:
    rows = build_rows()
    fields = [
        "name", "aliases", "psychoactive_class", "chemical_class", "categories",
        "cas", "pubchem_cid", "coarse_legal_class", "legal_basis",
        "intl_control", "intl_match_term", "intl_match_basis", "confidence",
        "intl_source_url", "has_country_map",
        "tripsit_url", "pw_url", "wikipedia_url", "erowid_url", "pubchem_url",
    ]
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} substances -> {OUT}")


if __name__ == "__main__":
    main()
