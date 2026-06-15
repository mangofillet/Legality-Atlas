"""Plotly figure factories. Pure functions: no Streamlit calls, return go.Figure."""

from __future__ import annotations

import functools

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


@functools.lru_cache(maxsize=1)
def _world_iso3() -> tuple[str, ...]:
    """All world ISO-3 codes (for the uniform class-level map). Uses Plotly's
    built-in gapminder country set — broad coverage without hardcoding."""
    return tuple(sorted(px.data.gapminder()["iso_alpha"].unique()))


def make_choropleth(
    map_df: pd.DataFrame,
    design: dict,
    status_filter: list[str] | None = None,
) -> go.Figure:
    """World choropleth coloured by legal status.

    ``map_df`` has one row per country (iso3, country, status, notes). Statuses
    not in ``status_filter`` (if given) are dimmed to the 'No data' grey so the
    user can isolate, e.g., only the 'Legal' countries.
    """
    palette = design["palette"]
    colors = design["status_colors"]
    nodata = colors["No data"]

    df = map_df.copy()
    if status_filter:
        keep = set(status_filter)
        df["display_status"] = df["status"].where(df["status"].isin(keep), "Dimmed")
    else:
        df["display_status"] = df["status"]

    fig = go.Figure()
    # One trace per status keeps a clean categorical legend in a fixed order.
    legend_states = [s for s in colors if s != "No data"]
    for status in legend_states:
        sub = df[df["display_status"] == status]
        if sub.empty:
            continue
        fig.add_trace(
            go.Choropleth(
                locations=sub["iso3"],
                locationmode="ISO-3",
                z=[1] * len(sub),
                text=sub["country"],
                customdata=sub[["status", "notes"]].to_numpy(),
                colorscale=[[0, colors[status]], [1, colors[status]]],
                showscale=False,
                name=status,
                showlegend=True,
                marker_line_color=palette["background"],
                marker_line_width=0.4,
                hovertemplate=(
                    "<b>%{text}</b><br>%{customdata[0]}"
                    "<extra></extra>"
                ),
            )
        )

    # Dimmed (filtered-out) countries, drawn without a legend entry.
    dimmed = df[df["display_status"] == "Dimmed"]
    if not dimmed.empty:
        fig.add_trace(
            go.Choropleth(
                locations=dimmed["iso3"],
                locationmode="ISO-3",
                z=[1] * len(dimmed),
                text=dimmed["country"],
                customdata=dimmed[["status", "notes"]].to_numpy(),
                colorscale=[[0, nodata], [1, nodata]],
                showscale=False,
                showlegend=False,
                marker_line_color=palette["background"],
                marker_line_width=0.4,
                hovertemplate="<b>%{text}</b><br>%{customdata[0]}<extra></extra>",
            )
        )

    fig.update_geos(
        projection_type="natural earth",
        showframe=False,
        showcoastlines=False,
        showland=True,
        landcolor=palette["land_nodata"],
        showocean=True,
        oceancolor=palette["ocean"],
        bgcolor="rgba(0,0,0,0)",
        lakecolor=palette["ocean"],
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color=palette["text"],
        margin=dict(l=0, r=0, t=10, b=0),
        height=520,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=-0.08,
            x=0,
            font=dict(size=12, color=palette["muted"]),
            bgcolor="rgba(0,0,0,0)",
        ),
        dragmode=False,
    )
    return fig


def make_class_map(color: str, label: str, design: dict,
                   note: str = "class-level estimate") -> go.Figure:
    """Uniform world map shaded a single colour. Used for catalog substances
    without curated per-country data: either a CLASS-LEVEL estimate, or an
    internationally-scheduled substance (controlled across signatory countries).
    Deliberately uniform so it can't be mistaken for granular country data."""
    palette = design["palette"]
    codes = list(_world_iso3())
    fig = go.Figure(
        go.Choropleth(
            locations=codes,
            locationmode="ISO-3",
            z=[1] * len(codes),
            colorscale=[[0, color], [1, color]],
            showscale=False,
            marker_line_color=palette["background"],
            marker_line_width=0.4,
            hovertemplate=f"%{{text}}<br>{label} ({note})<extra></extra>",
            text=codes,
        )
    )
    fig.update_geos(
        projection_type="natural earth",
        showframe=False, showcoastlines=False, showland=True,
        landcolor=palette["land_nodata"], showocean=True,
        oceancolor=palette["ocean"], bgcolor="rgba(0,0,0,0)",
        lakecolor=palette["ocean"],
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font_color=palette["text"], margin=dict(l=0, r=0, t=10, b=0),
        height=420, dragmode=False,
    )
    return fig


def make_status_bar(counts: dict[str, int], design: dict) -> go.Figure:
    """Horizontal bar of country counts per status for the current slice."""
    palette = design["palette"]
    colors = design["status_colors"]
    items = [(s, c) for s, c in counts.items() if c > 0 and s != "No data"]
    items.reverse()  # largest legend categories at the top of the bar
    labels = [s for s, _ in items]
    values = [c for _, c in items]

    fig = go.Figure(
        go.Bar(
            x=values,
            y=labels,
            orientation="h",
            marker_color=[colors[s] for s in labels],
            text=values,
            textposition="outside",
            textfont=dict(color=palette["text"]),
            hovertemplate="%{y}: %{x} countries<extra></extra>",
        )
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color=palette["muted"],
        margin=dict(l=0, r=20, t=10, b=10),
        height=240,
        xaxis=dict(showgrid=False, zeroline=False, visible=False),
        yaxis=dict(showgrid=False, tickfont=dict(size=12)),
    )
    return fig
