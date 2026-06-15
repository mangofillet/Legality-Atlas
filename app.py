"""Drug & Psychedelic Legality Atlas — Streamlit dashboard.

A clean, technical dashboard for exploring the legal status of drugs,
psychedelics, nootropics, peptides and related substances by country.

    streamlit run app.py        # or:  uv run streamlit run app.py

DISCLAIMER: the data is a curated, approximate snapshot for information and
education only. It is NOT legal advice. Verify against the linked sources.
"""

from __future__ import annotations

import streamlit as st

from src import data_loader as dl
from src import graphs

st.set_page_config(
    page_title="Legality Atlas",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

DESIGN = dl.load_design()
PALETTE = DESIGN["palette"]
STATUS_COLORS = DESIGN["status_colors"]


# --------------------------------------------------------------------- styling
def inject_css() -> None:
    p = PALETTE
    st.markdown(
        f"""
        <style>
        html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
            background-color: {p['background']};
        }}
        [data-testid="stSidebar"] {{
            background-color: #111111;
            border-right: 1px solid {p['border']};
        }}
        .block-container {{ padding-top: 2.2rem; padding-bottom: 2rem; }}

        /* Header */
        .atlas-title {{
            font-size: 30px; font-weight: 800; color: {p['text']};
            letter-spacing: -0.01em; margin-bottom: 2px;
        }}
        .atlas-title span {{ color: {p['accent']}; }}
        .atlas-sub {{
            color: {p['muted']}; font-size: 13px; letter-spacing: 0.02em;
            margin-bottom: 2px;
        }}
        .atlas-disclaimer {{
            color: #7a6a3a; font-size: 12px; border-left: 2px solid #e67e22;
            padding-left: 10px; margin: 10px 0 4px 0;
        }}

        /* Tabs */
        [data-testid="stTabs"] [role="tablist"] {{
            border-bottom: 2px solid {p['border']}; gap: 4px;
        }}
        [data-testid="stTabs"] button[role="tab"] {{
            color: {p['muted']}; font-size: 13px; font-weight: 600;
            letter-spacing: 0.06em; text-transform: uppercase;
            border-radius: 2px 2px 0 0; padding: 6px 18px;
        }}
        [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
            color: {p['text']}; border-bottom: 2px solid {p['accent']};
            background-color: transparent;
        }}

        /* Metric cards */
        [data-testid="stMetric"] {{
            background-color: {p['surface']}; border: 1px solid {p['border']};
            border-radius: 6px; padding: 14px 18px;
        }}
        [data-testid="stMetricLabel"] {{
            color: {p['muted']} !important; font-size: 11px;
            text-transform: uppercase; letter-spacing: 0.06em;
        }}
        [data-testid="stMetricValue"] {{
            color: {p['text']} !important; font-size: 26px; font-weight: 700;
        }}

        /* Status chips + detail cards */
        .chip {{
            display: inline-block; padding: 2px 10px; border-radius: 11px;
            font-size: 12px; font-weight: 700; color: #0d0d0d;
        }}
        .detail-card {{
            background-color: {p['surface']}; border: 1px solid {p['border']};
            border-radius: 6px; padding: 12px 16px; margin-bottom: 8px;
        }}
        .detail-sub {{ color: {p['muted']}; font-size: 11px;
            text-transform: uppercase; letter-spacing: 0.05em; }}
        .detail-note {{ color: #b9b9b9; font-size: 12.5px; margin-top: 6px; }}
        .legend-row {{ color: {p['muted']}; font-size: 12.5px; margin: 2px 0; }}
        a {{ color: {p['accent']}; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def chip(status: str) -> str:
    color = STATUS_COLORS.get(status, STATUS_COLORS["No data"])
    text_color = "#0d0d0d" if status != "Illegal" else "#ffffff"
    return f'<span class="chip" style="background:{color};color:{text_color}">{status}</span>'


def class_chip(legal_class: str) -> str:
    color = dl.catalog_class_color(DESIGN, legal_class)
    dark_text = color not in ("#e74c3c", "#9b59b6", "#7f8c8d", "#3a3a3a")
    tc = "#0d0d0d" if dark_text else "#ffffff"
    return f'<span class="chip" style="background:{color};color:{tc}">{legal_class}</span>'


# ------------------------------------------------------------------------- app
inject_css()
df = dl.load_legality()
as_of = dl.as_of(df)

# ----- Sidebar controls (toggles) -----
st.sidebar.markdown("### Controls")

category = st.sidebar.selectbox("Category", dl.categories(df))
substance = st.sidebar.selectbox("Substance", dl.substances_in(df, category))

available_uses = dl.use_types(df, substance)
if len(available_uses) > 1:
    use_type = st.sidebar.radio(
        "Use type", available_uses, horizontal=True,
        format_func=str.capitalize,
    )
else:
    use_type = available_uses[0]

st.sidebar.divider()
present_statuses = [
    s for s in dl.status_order(DESIGN)
    if s != "No data" and s in set(dl.slice_map(df, substance, use_type)["status"])
]
status_filter = st.sidebar.multiselect(
    "Highlight statuses",
    present_statuses,
    default=present_statuses,
    help="Countries with other statuses are dimmed on the map.",
)

st.sidebar.divider()
country_opts = dl.country_options(df)
sel_iso = st.sidebar.selectbox(
    "Country detail",
    options=[iso for iso, _ in country_opts],
    format_func=lambda iso: dict(country_opts)[iso],
)

# ----- Header -----
st.markdown(
    f'<div class="atlas-title">Legality <span>Atlas</span></div>'
    f'<div class="atlas-sub">Legal status of drugs, psychedelics, nootropics & peptides '
    f'by country &nbsp;·&nbsp; snapshot as of {as_of}</div>'
    f'<div class="atlas-disclaimer">Curated, approximate data for information only — '
    f'<b>not legal advice</b>. Laws change often and vary sub-nationally. '
    f'Verify against the source linked under each substance.</div>',
    unsafe_allow_html=True,
)

map_df = dl.slice_map(df, substance, use_type)
counts = dl.summary_counts(map_df, DESIGN)
source_url = dl.source_for(df, substance, use_type)

catalog = dl.load_catalog()

tab_map, tab_country, tab_catalog, tab_table, tab_about = st.tabs(
    ["Map", "Country detail", f"Catalog ({len(catalog)})", "Data table", "About"]
)

# ============================================================== MAP ===========
with tab_map:
    label = substance if use_type == "general" else f"{substance} ({use_type})"
    st.markdown(f"#### {label} &nbsp;·&nbsp; legal status worldwide", unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Legal", counts.get("Legal", 0))
    c2.metric("Decriminalized", counts.get("Decriminalized", 0))
    c3.metric("Restricted", counts.get("Medical/therapeutic only", 0)
              + counts.get("Prescription only", 0) + counts.get("Unregulated/grey-market", 0))
    c4.metric("Illegal", counts.get("Illegal", 0))

    st.plotly_chart(
        graphs.make_choropleth(map_df, DESIGN, status_filter),
        width="stretch",
        config={"displayModeBar": False},
    )
    if source_url:
        st.markdown(
            f'<div class="atlas-sub">Source: '
            f'<a href="{source_url}" target="_blank">{source_url}</a></div>',
            unsafe_allow_html=True,
        )

# =========================================================== COUNTRY ==========
with tab_country:
    detail = dl.country_detail(df, sel_iso)
    cname = detail.iloc[0]["country"] if not detail.empty else sel_iso
    region = detail.iloc[0]["region"] if not detail.empty else ""
    st.markdown(f"#### {cname} &nbsp;<span class='detail-sub'>{region}</span>",
                unsafe_allow_html=True)

    cur_cat = None
    for _, row in detail.iterrows():
        if row["category"] != cur_cat:
            cur_cat = row["category"]
            st.markdown(f"<div class='detail-sub' style='margin-top:10px'>{cur_cat}</div>",
                        unsafe_allow_html=True)
        sub_label = row["substance"]
        if row["use_type"] in ("recreational", "medical"):
            sub_label += f" · {row['use_type']}"
        note = f"<div class='detail-note'>{row['notes']}</div>" if row["notes"] else ""
        src = (f"<div class='detail-note'><a href=\"{row['source_url']}\" "
               f"target=\"_blank\">source ↗</a></div>")
        st.markdown(
            f"<div class='detail-card'>"
            f"<b style='color:#fff'>{sub_label}</b> &nbsp; {chip(row['status'])}"
            f"{note}{src}</div>",
            unsafe_allow_html=True,
        )

# =========================================================== CATALOG =========
with tab_catalog:
    st.markdown(
        f"#### Substance catalog &nbsp;·&nbsp; {len(catalog)} substances "
        f"from open drug databases",
        unsafe_allow_html=True,
    )
    n_intl = int((catalog["intl_control"] != "").sum()) if not catalog.empty else 0
    n_curated = int((catalog["has_country_map"] != "").sum()) if not catalog.empty else 0
    st.markdown(
        "<div class='atlas-sub'>Merged from "
        "<a href='https://tripsit.me' target='_blank'>TripSit</a> + "
        "<a href='https://psychonautwiki.org' target='_blank'>PsychonautWiki</a>. "
        f"<b>{n_curated + n_intl}</b> substances link to a real legality map: "
        f"<b>{n_curated}</b> with curated per-country data, and <b>{n_intl}</b> "
        "matched to the <b>UN 1961/1971 drug-control conventions</b> (controlled "
        "across all signatory countries). Chemical identity is pinned via "
        "<b>PubChem CAS/CID</b>, and matches are resolved through formal synonyms "
        "with a shown <b>confidence</b> + the exact matched term. The rest carry a "
        "coarse class-level estimate. <b>Click any row</b> for its map, evidence "
        "and source-discovery links.</div>",
        unsafe_allow_html=True,
    )

    if catalog.empty:
        st.warning("Catalog not built yet. Run `python data/build_catalog.py`.")
    else:
        f1, f2, f3 = st.columns([2, 1.4, 1.4])
        q = f1.text_input("Search name / alias", placeholder="e.g. ketamine, LSD, 2C-B")
        legal_sel = f2.multiselect(
            "Legal class", dl.catalog_legal_classes(catalog), default=[]
        )
        psy_sel = f3.multiselect(
            "Psychoactive class", dl.catalog_psy_classes(catalog), default=[]
        )
        view = dl.filter_catalog(catalog, q, legal_sel, psy_sel).reset_index(drop=True)

        st.markdown(
            f"<div class='atlas-sub'>{len(view)} of {len(catalog)} substances "
            "&nbsp;·&nbsp; click a row to open its legality map</div>",
            unsafe_allow_html=True,
        )
        disp = view.copy()
        disp["map?"] = disp.apply(
            lambda x: "✓ curated" if x["has_country_map"]
            else ("⚖ UN-scheduled" if x["intl_control"] else ""), axis=1)
        show = disp[[
            "name", "cas", "psychoactive_class", "coarse_legal_class",
            "intl_control", "confidence", "map?", "wikipedia_url", "pw_url",
        ]].rename(columns={
            "cas": "CAS",
            "psychoactive_class": "class",
            "coarse_legal_class": "legal class",
            "intl_control": "UN schedule",
        })
        event = st.dataframe(
            show,
            width="stretch",
            height=420,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            key="catalog_table",
            column_config={
                "map?": st.column_config.TextColumn("map?", width="small"),
                "wikipedia_url": st.column_config.LinkColumn("Wikipedia", display_text="↗"),
                "pw_url": st.column_config.LinkColumn("PsychonautWiki", display_text="↗"),
            },
        )
        st.download_button(
            "Download catalog CSV",
            catalog.to_csv(index=False).encode("utf-8"),
            file_name="catalog.csv",
            mime="text/csv",
        )

        # ---- Selected substance: show its legality map + references ----
        rows = event.selection.rows
        if rows:
            r = view.iloc[rows[0]]
            st.divider()
            cls = r["psychoactive_class"] or r["categories"] or "—"
            st.markdown(
                f"### {r['name']} &nbsp;<span class='detail-sub'>{cls}</span>",
                unsafe_allow_html=True,
            )
            if r["aliases"]:
                st.markdown(f"<div class='atlas-sub'>aka {r['aliases']}</div>",
                            unsafe_allow_html=True)
            # Chemical identity (pins which compound this is).
            ident = []
            if r["cas"]:
                ident.append(f"CAS <b>{r['cas']}</b>")
            if r["pubchem_url"]:
                ident.append(f"<a href='{r['pubchem_url']}' target='_blank'>"
                             f"PubChem CID {r['pubchem_cid']} ↗</a>")
            if ident:
                st.markdown("<div class='atlas-sub'>" + " &nbsp;·&nbsp; ".join(ident)
                            + "</div>", unsafe_allow_html=True)

            curated = dl.curated_substance_for(df, r["name"])
            if curated:
                # Real per-country choropleth, just like the Map tab.
                uts = dl.use_types(df, curated)
                ut = uts[0]
                if len(uts) > 1:
                    ut = st.radio("Use type", uts, horizontal=True,
                                  format_func=str.capitalize, key="cat_ut")
                cmap = dl.slice_map(df, curated, ut)
                ccounts = dl.summary_counts(cmap, DESIGN)
                st.success(f"Detailed per-country data available for **{curated}**.")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("Legal", ccounts.get("Legal", 0))
                m2.metric("Decriminalized", ccounts.get("Decriminalized", 0))
                m3.metric("Restricted",
                          ccounts.get("Medical/therapeutic only", 0)
                          + ccounts.get("Prescription only", 0)
                          + ccounts.get("Unregulated/grey-market", 0))
                m4.metric("Illegal", ccounts.get("Illegal", 0))
                st.plotly_chart(graphs.make_choropleth(cmap, DESIGN, None),
                                width="stretch", config={"displayModeBar": False})
                csrc = dl.source_for(df, curated, ut)
                if csrc:
                    st.markdown(
                        f"<div class='atlas-sub'>Source: "
                        f"<a href='{csrc}' target='_blank'>{csrc}</a></div>",
                        unsafe_allow_html=True)
            elif r["intl_control"]:
                # Tier 2: matched to a UN convention — controlled in signatory
                # countries. A real, citable per-country status.
                color = STATUS_COLORS["Illegal"]
                conf = r["confidence"]
                badge = {"high": "🟢 high", "medium": "🟡 medium"}.get(conf, conf)
                st.info(
                    f"**{r['intl_control']}** — controlled under the UN drug-control "
                    "conventions, i.e. **controlled in all 180+ signatory countries** "
                    "(national penalties vary).")
                st.markdown(
                    f"<div class='detail-card'><div class='detail-sub'>match evidence "
                    f"&nbsp;·&nbsp; confidence: {badge}</div>"
                    f"<div class='detail-note'>Matched <b>“{r['intl_match_term']}”</b> "
                    f"(via {r['intl_match_basis']}) to the convention schedule.</div></div>",
                    unsafe_allow_html=True)
                st.plotly_chart(
                    graphs.make_class_map(
                        color, r["intl_control"], DESIGN,
                        note="UN-scheduled · signatory countries"),
                    width="stretch", config={"displayModeBar": False})
                if r["intl_source_url"]:
                    st.markdown(
                        f"<div class='atlas-sub'>Source: <a href='{r['intl_source_url']}' "
                        f"target='_blank'>{r['intl_source_url']}</a> "
                        "&nbsp;·&nbsp; cross-check the chemical identity via the CAS / "
                        "PubChem links above.</div>",
                        unsafe_allow_html=True)
            else:
                # Tier 3: no curated or international data — class-level estimate.
                lc = r["coarse_legal_class"]
                color = dl.catalog_class_color(DESIGN, lc)
                st.markdown(
                    f"<div class='detail-card'>{class_chip(lc)}"
                    f"<div class='detail-note'>{r['legal_basis']}</div></div>",
                    unsafe_allow_html=True)
                st.warning(
                    "No verified **per-country** data for this substance. The map "
                    "below is a **class-level estimate** (one colour worldwide), "
                    "not country-specific. Use the sources below to dig in.")
                st.plotly_chart(graphs.make_class_map(color, lc, DESIGN),
                                width="stretch", config={"displayModeBar": False})

            # ---- Source-discovery panel (always shown) ----
            disc = [
                ("Wikipedia (legal status)", r["wikipedia_url"]),
                ("PsychonautWiki", r["pw_url"]),
                ("TripSit", r["tripsit_url"]),
                ("Erowid", r["erowid_url"]),
                ("PubChem", r["pubchem_url"]),
            ]
            chips = " &nbsp;·&nbsp; ".join(
                f"<a href='{u}' target='_blank'>{name} ↗</a>"
                for name, u in disc if u
            )
            st.markdown(
                "<div class='detail-sub' style='margin-top:10px'>Discover / verify "
                f"sources</div><div class='atlas-sub'>{chips}</div>",
                unsafe_allow_html=True)

# ============================================================ TABLE ===========
with tab_table:
    st.markdown("#### Full dataset")
    show_cols = ["country", "region", "category", "substance", "use_type",
                 "status", "notes", "source_url", "as_of"]
    st.dataframe(df[show_cols], width="stretch", height=480)
    st.download_button(
        "Download CSV",
        df.to_csv(index=False).encode("utf-8"),
        file_name="legality.csv",
        mime="text/csv",
    )

# ============================================================ ABOUT ===========
with tab_about:
    st.markdown("#### About this dashboard")
    st.markdown(
        f"""
The **Legality Atlas** maps the legal status of selected substances across
{df['country'].nunique()} countries, snapshot **as of {as_of}**.

**How to read the map.** Each country is coloured by its status for the
selected substance and use-type. Use the sidebar to switch category/substance,
toggle recreational vs. medical (cannabis), highlight specific statuses, and
open a country's full breakdown.

**Status meanings**
"""
    )
    descriptions = {
        "Legal": "Permitted for the selected use type.",
        "Decriminalized": "Illegal, but personal use is an administrative — not criminal — matter.",
        "Medical/therapeutic only": "Lawful only through a medical or supervised-therapy channel.",
        "Prescription only": "Lawful only with a doctor's prescription.",
        "Unregulated/grey-market": "Not an approved medicine and not clearly prohibited; sold as a 'research'/supplement item.",
        "Illegal": "Prohibited.",
        "No data": "Country not covered in this curated dataset.",
    }
    for status, desc in descriptions.items():
        st.markdown(
            f"<div class='legend-row'>{chip(status)} &nbsp; {desc}</div>",
            unsafe_allow_html=True,
        )

    st.markdown(
        """
---
#### Two data tiers

**1. Curated per-country legality** (Map · Country detail · Data table) — a
hand-curated set of headline substances across ~60 countries. Accurate-as-I-can,
fully sourced per row, but small.

**2. Substance catalog** (Catalog tab) — ~710 substances merged from the open
[TripSit](https://tripsit.me) and [PsychonautWiki](https://psychonautwiki.org)
databases. Clicking a substance opens the best available legality map, in three
tiers:

- **Curated** — full per-country choropleth (the headline substances above).
- **Internationally controlled** — substances matched to the **UN 1961 / 1971
  drug-control conventions** (harvested from the convention schedules). These are
  controlled across all 180+ signatory countries — a real, citable status, with
  the convention linked as the source.
- **Class-level estimate** — everything else gets a single coarse class
  (e.g. "research chemical, often unscheduled"), clearly labelled as *not*
  country-specific.

**Certainty layer.** Each substance is resolved against **PubChem** to pin its
chemical identity (**CAS number + CID**) and to harvest formal-name synonyms.
UN-schedule matching runs over the primary name, aliases *and* those synonyms —
so chemicals scheduled under a formal name (MDMA, GHB, DOB…) are caught — and
every match records the **exact term it matched**, **how** (name/alias/synonym),
and a **confidence** level (high/medium). Every substance also shows
**source-discovery links** (Wikipedia legal-status, PsychonautWiki, TripSit,
Erowid, PubChem). Rebuild with `python data/build_catalog.py` (PubChem results
are cached in `data/pubchem_cache.json`).

---
#### Data provenance & honesty note

The curated dataset is a **hand-curated snapshot**, organised around the structure of
the public reference articles linked per substance (the `source_url` column,
visible on the Map tab and in the Country detail cards). The values were **not
scraped or individually verified against primary legal texts** — they are an
approximate starting point.

**Always verify against the linked source before relying on any value.** Drug
law changes frequently and often varies sub-nationally (e.g. by US state or
Australian state/territory), which a single country colour cannot capture. This
tool is for information and education only and is **not legal advice**.

To extend or correct the data, edit `data/build_dataset.py` and re-run it.
"""
    )
