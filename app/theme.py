"""Visual style of the FuelPass app: colours, Plotly template, CSS and HTML blocks.

Dark theme: night-blue background, cards with a thin border, an orange-amber
glow (the colour of fuel). Colours follow one rule: the same thing always has
the same colour (increases orange, decreases blue, asymmetry violet).
The chart colours were checked with a colour-blindness validator on the dark
background (lightness band, contrast >= 3:1, distinct for colour-blind readers).
The illustration and the icons are original SVG drawn for this app.
"""

import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ---------------------------------------------------------------- colours
BG = "#0B1020"                       # page background (night blue)
CARD = "#121830"                     # card surface
BORDER = "rgba(255,255,255,0.08)"
INK, INK_2, INK_3 = "#E8EBF3", "#A3ACC2", "#8A93AB"   # text: primary, secondary, muted
GRID, AXIS = "rgba(255,255,255,0.07)", "rgba(255,255,255,0.22)"
FUEL_A, FUEL_B = "#FF6A3D", "#FFB020"                   # orange -> amber gradient (UI)

# chart series (validated on the dark background)
BLUE, ORANGE, TEAL, VIOLET = "#338CED", "#F2622E", "#0FA898", "#9887EF"
COLOR = {
    "pump": BLUE, "net": ORANGE, "brent": TEAL,           # price levels
    "increase": ORANGE, "decrease": BLUE, "asymmetry": VIOLET,
    "grezzo": BLUE, "corretto": ORANGE, "did": TEAL,       # excise methods
    "prodotto": ORANGE,                                    # refined-product cost
    "ours": BLUE, "official": ORANGE,                      # validation
}
# diverging scale for the province map: faster decreases (blue) vs faster increases (orange)
DIVERGING = [[0.0, BLUE], [0.5, "#8A93AB"], [1.0, ORANGE]]

TEXT_FONT = '"Inter", system-ui, -apple-system, "Segoe UI", sans-serif'
HEAD_FONT = '"Space Grotesk", "Inter", system-ui, sans-serif'


def rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


# ---------------------------------------------------------------- Plotly template
def register_template() -> None:
    """One dark template for every chart: transparent background, light grid."""
    axis = dict(linecolor=AXIS, tickcolor=AXIS, ticks="outside", ticklen=4,
                zeroline=False, title_font=dict(size=12, color=INK_2),
                tickfont=dict(size=12, color=INK_2), automargin=True)
    pio.templates["fuelpass_dark"] = go.layout.Template(
        layout=go.Layout(
            font=dict(family=TEXT_FONT, size=13, color=INK_2),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            colorway=[BLUE, ORANGE, TEAL, VIOLET],
            margin=dict(l=8, r=16, t=40, b=8),
            xaxis=dict(axis, showgrid=False, showline=True),
            yaxis=dict(axis, showgrid=True, gridcolor=GRID, gridwidth=1,
                       showline=False, ticks=""),
            legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0,
                        font=dict(size=12, color=INK_2), bgcolor="rgba(0,0,0,0)"),
            hoverlabel=dict(bgcolor="#161D36", bordercolor="rgba(255,255,255,0.15)",
                            font=dict(family=TEXT_FONT, size=12, color=INK)),
            barcornerradius=4,
            geo=dict(bgcolor="rgba(0,0,0,0)", landcolor="#161D36",
                     countrycolor="#2A3352", coastlinecolor="#2A3352",
                     showocean=True, oceancolor=BG, showframe=False,
                     lakecolor=BG),
        ),
        data=dict(scatter=[go.Scatter(line=dict(width=2))]),
    )
    pio.templates.default = "fuelpass_dark"


# Buttons kept in the Plotly toolbar: zoom in, zoom out, reset, download PNG.
MODEBAR_XY = ["zoomIn2d", "zoomOut2d", "autoScale2d", "toImage"]
MODEBAR_GEO = ["zoomInGeo", "zoomOutGeo", "resetGeo", "toImage"]
PERIODS = [dict(count=6, label="6M", step="month", stepmode="backward"),
           dict(count=1, label="1Y", step="year", stepmode="backward"),
           dict(count=2, label="2Y", step="year", stepmode="backward"),
           dict(label="All", step="all")]


def _is_date(values) -> bool:
    return getattr(values, "dtype", None) is not None and values.dtype.kind == "M"


def chart(fig: go.Figure, unit: str = "", fmt: str = ".2f",
          x_label: str = "Day") -> None:
    """Draw any Plotly figure the same way: no drag or wheel zoom, a minimal toolbar,
    unified hover with a spike line, and period buttons + range slider on date axes.

    unit / fmt: how line values read in the hover label (e.g. "€/l", ".2f" or ".2%").
    x_label: hover title for numeric x axes (days around an event).
    """
    geo = any(t.type == "scattergeo" for t in fig.data)
    lines = not geo and all(t.type == "scatter" and (t.mode or "lines") == "lines"
                            for t in fig.data)
    dates = lines and any(_is_date(t.x) for t in fig.data)

    fig.update_layout(
        dragmode=False,                       # dragging scrolls the page, never zooms
        modebar=dict(bgcolor="rgba(0,0,0,0)", color=INK_3, activecolor=FUEL_A,
                     orientation="h"))

    if lines:
        value = f"%{{y:{fmt}}}" + (f" {unit}" if unit else "")
        for t in fig.data:
            if t.hoverinfo != "skip":
                t.hovertemplate = value
        fig.update_layout(hovermode="x unified", hoverdistance=-1)
        fig.update_xaxes(showspikes=True, spikemode="across", spikesnap="cursor",
                         spikethickness=1, spikedash="solid",
                         spikecolor="rgba(255,255,255,0.35)")
        if not dates:
            fig.update_xaxes(unifiedhovertitle=dict(text=f"{x_label} %{{x}}"))

    # leave room between a top legend and the toolbar (top right) on narrow charts
    legend_on_top = (fig.layout.showlegend is not False
                     and sum(t.showlegend is not False for t in fig.data) > 1)
    if legend_on_top and not dates and not geo and fig.layout.margin.t is None:
        fig.update_layout(margin=dict(t=60))

    if dates:
        fig.update_xaxes(
            hoverformat="%-d %b %Y",
            rangeselector=dict(
                buttons=PERIODS, x=0, xanchor="left", y=1.02, yanchor="bottom",
                bgcolor="rgba(255,255,255,0.04)", activecolor=rgba(FUEL_A, 0.28),
                bordercolor="rgba(255,255,255,0.12)", borderwidth=1,
                font=dict(color=INK, size=12)),
            rangeslider=dict(visible=True, thickness=0.07, bgcolor="rgba(255,255,255,0.03)",
                             bordercolor="rgba(255,255,255,0.12)", borderwidth=1))
        # legend at the very top, period buttons between legend and plot
        has_legend = fig.layout.showlegend is not False and len(fig.data) > 1
        fig.update_layout(legend=dict(yref="container", y=0.985, yanchor="top"),
                          margin=dict(t=86 if has_legend else 48))

    st.plotly_chart(fig, width="stretch", theme=None, config=dict(
        displayModeBar=True, displaylogo=False, scrollZoom=False,
        modeBarButtons=[MODEBAR_GEO if geo else MODEBAR_XY],
        toImageButtonOptions=dict(format="png", filename="fuelpass_chart", scale=2)))


def ref_line(fig: go.Figure, y: float | None = None, x=None, label: str = "") -> None:
    """Hairline reference line (zero, full pass-through, a policy date)."""
    common = dict(line=dict(color=INK_3, width=1), annotation_text=label,
                  annotation_font=dict(size=11, color=INK_2))
    if y is not None:
        fig.add_hline(y=y, annotation_position="top left", **common)
    else:
        fig.add_vline(x=x, annotation_position="top right", **common)


# ---------------------------------------------------------------- icons (original SVG)
def _icon(body: str, size: int = 22) -> str:
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{body}</svg>')


ICONS = {
    "updown": _icon('<path d="M7 19V5"/><path d="M3 9l4-4 4 4"/><path d="M17 5v14"/>'
                    '<path d="M13 15l4 4 4-4"/>'),
    "percent": _icon('<circle cx="7" cy="7" r="2.5"/><circle cx="17" cy="17" r="2.5"/>'
                     '<path d="M19 5L5 19"/>'),
    "sign": _icon('<path d="M12 3v18"/><path d="M5 6h11l3 3-3 3H5z"/><path d="M8 21h8"/>'),
    "data": _icon('<ellipse cx="12" cy="5" rx="7" ry="3"/>'
                  '<path d="M5 5v14c0 1.7 3.1 3 7 3s7-1.3 7-3V5"/>'
                  '<path d="M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/>'),
    "model": _icon('<path d="M3 21h18"/><path d="M3 17l6-6 4 4 8-8"/>'
                   '<path d="M15 7h6v6"/>'),
    "results": _icon('<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.8 2.8L16 9.5"/>'),
}

# brand marks, used only to link to the author's own profiles
LINKEDIN_LOGO = (
    '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">'
    '<path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 '
    '1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 '
    '4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 1 1 0-4.125 2.062 2.062 0 0 1 '
    '0 4.125zM7.119 20.452H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542'
    'C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 '
    '22.222 0h.003z"/></svg>')
GITHUB_LOGO = (
    '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">'
    '<path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258'
    '.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 '
    '17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 '
    '1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 '
    '0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 '
    '1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 '
    '2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096'
    '.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 '
    '12.297c0-6.627-5.373-12-12-12"/></svg>')

# Hero illustration: a stylised fuel pump; an orange line climbs like a rocket,
# a blue line drifts down like a feather. Lines are drawn with pathLength="1"
# so the drawing animation does not need the real path length.
HERO_SVG = (
    '<svg class="fp-illu" viewBox="0 0 420 300" role="img" '
    'aria-label="Fuel pump with a line rising like a rocket and one falling like a feather">'
    '<defs>'
    f'<linearGradient id="fpFuel" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="{FUEL_A}"/>'
    f'<stop offset="1" stop-color="{FUEL_B}"/></linearGradient>'
    '<linearGradient id="fpBody" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1C2546"/>'
    '<stop offset="1" stop-color="#11172C"/></linearGradient>'
    f'<radialGradient id="fpGlow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{FUEL_A}" stop-opacity="0.28"/>'
    f'<stop offset="1" stop-color="{FUEL_A}" stop-opacity="0"/></radialGradient>'
    '</defs>'
    '<g stroke="rgba(255,255,255,0.05)" stroke-width="1">'
    '<path d="M170 60H410M170 120H410M170 180H410M170 240H410"/></g>'
    '<circle cx="100" cy="160" r="120" fill="url(#fpGlow)"/>'
    # pump
    '<rect x="34" y="66" width="122" height="22" rx="9" fill="#232C4D"/>'
    '<rect x="42" y="80" width="106" height="172" rx="16" fill="url(#fpBody)" stroke="rgba(255,255,255,0.12)"/>'
    '<rect x="58" y="100" width="74" height="46" rx="9" fill="#0B1020" stroke="url(#fpFuel)" stroke-width="1.5"/>'
    '<rect x="67" y="113" width="44" height="6" rx="3" fill="url(#fpFuel)"/>'
    '<rect x="67" y="126" width="28" height="6" rx="3" fill="rgba(255,255,255,0.22)"/>'
    '<rect x="60" y="162" width="70" height="62" rx="11" fill="rgba(255,255,255,0.04)" stroke="rgba(255,255,255,0.06)"/>'
    '<path d="M95 174c8 10 12 16 12 22a12 12 0 0 1-24 0c0-6 4-12 12-22z" fill="url(#fpFuel)"/>'
    '<rect x="30" y="250" width="130" height="12" rx="6" fill="#232C4D"/>'
    '<path d="M148 118c34 0 36 52 26 92" stroke="#2A3456" stroke-width="7" fill="none" stroke-linecap="round"/>'
    '<rect x="164" y="206" width="18" height="30" rx="5" fill="#2A3456"/>'
    # rocket line (costs up, prices up fast)
    '<path class="fp-draw" d="M188 246L228 222L262 230L306 156L356 78" '
    'stroke="url(#fpFuel)" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    '<g transform="translate(360 72) rotate(32)"><g class="fp-rocket">'
    '<path d="M0-14C7-7 7 6 5 11H-5C-7 6-7-7 0-14z" fill="#FFB020"/>'
    '<circle cx="0" cy="-2" r="2.4" fill="#0B1020"/>'
    '<path d="M-5 5L-10 12H-4zM5 5L10 12H4z" fill="#FF6A3D"/>'
    '<path class="fp-flame" d="M-3 12Q0 22 3 12z" fill="#FF6A3D"/></g></g>'
    # feather line (costs down, prices down slowly)
    f'<path class="fp-draw2" d="M188 96C236 100 252 150 292 170S342 214 378 220" '
    f'stroke="{BLUE}" stroke-width="3" fill="none" stroke-linecap="round"/>'
    '<g transform="translate(384 222) rotate(70)"><g class="fp-feather">'
    f'<path d="M0-17C10-9 10 8 0 17C-10 8-10-9 0-17z" fill="{rgba(BLUE, 0.22)}" stroke="{BLUE}" stroke-width="1.5"/>'
    f'<path d="M0-17V24M0-6L5-10M0 0L-5-4M0 6L5 2" stroke="{BLUE}" stroke-width="1.2" stroke-linecap="round"/>'
    '</g></g>'
    '</svg>')


# ---------------------------------------------------------------- CSS
CSS = f"""
<style>
/* page background with an orange-amber glow at the top */
.stApp {{
  background:
    radial-gradient(1100px 420px at 50% -120px, rgba(255,106,61,0.20), rgba(255,176,32,0.07) 45%, rgba(11,16,32,0) 75%),
    {BG};
}}
header[data-testid="stHeader"] {{ background: transparent; }}
.block-container {{ max-width: 1200px; padding-top: 2.4rem; padding-bottom: 3rem; }}
h1, h2, h3, h4 {{ font-family: {HEAD_FONT}; letter-spacing: -0.02em; }}

/* hero */
.fp-hero {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr); gap: 2.5rem; align-items: center;
            padding: 0.5rem 0 1.6rem 0; }}
.fp-chip {{ display: inline-flex; align-items: center; gap: 0.45rem; padding: 0.3rem 0.8rem;
            border: 1px solid rgba(255,176,32,0.35); border-radius: 999px;
            background: rgba(255,106,61,0.08); color: #FFC56B; font-size: 0.8rem;
            font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; }}
.fp-chip i {{ width: 7px; height: 7px; border-radius: 50%; background: {FUEL_B};
              box-shadow: 0 0 10px {FUEL_B}; display: inline-block; }}
.fp-hero h1.fp-title {{ font-family: {HEAD_FONT} !important; font-size: clamp(2.8rem, 6vw, 4.6rem) !important; font-weight: 700;
             line-height: 1.0 !important; letter-spacing: -0.04em; color: {INK}; margin: 1rem 0 0 0; padding: 0 !important; }}
.fp-grad {{ background: linear-gradient(90deg, {FUEL_A}, {FUEL_B}); -webkit-background-clip: text;
            background-clip: text; color: transparent; }}
.fp-subtitle {{ font-size: 1.12rem; line-height: 1.6; color: {INK_2}; margin: 1.3rem 0 1.5rem 0 !important;
                max-width: 36rem; }}
.fp-actions {{ display: flex; flex-wrap: wrap; gap: 0.7rem; align-items: center; }}
.fp-btns {{ display: flex; flex-wrap: nowrap; gap: 0.6rem; }}
.fp-by {{ color: {INK_2}; font-size: 0.95rem; margin-right: 0.3rem; }}
.fp-by b {{ color: {INK}; font-weight: 600; }}
.fp-btn {{ display: inline-flex; align-items: center; gap: 0.55rem; padding: 0.6rem 1.05rem;
           border-radius: 10px; font-weight: 600; font-size: 0.95rem; color: #FFFFFF !important;
           text-decoration: none !important; transition: transform .15s ease, box-shadow .15s ease,
           background .15s ease; }}
.fp-btn:hover {{ transform: translateY(-2px); }}
.fp-btn:focus-visible {{ outline: 2px solid {FUEL_B}; outline-offset: 2px; }}
.fp-linkedin {{ background: #0A66C2; box-shadow: 0 6px 18px rgba(10,102,194,0.35); }}
.fp-linkedin:hover {{ background: #0B74DA; box-shadow: 0 10px 24px rgba(10,102,194,0.5); }}
.fp-github {{ background: #161B22; border: 1px solid rgba(255,255,255,0.16); }}
.fp-github:hover {{ background: #21262D; box-shadow: 0 10px 24px rgba(0,0,0,0.45); }}
.fp-illu {{ width: 100%; max-width: 620px; height: auto; display: block; margin-left: auto; }}

/* hero animation (light, and off for readers who prefer less motion) */
.fp-draw, .fp-draw2 {{ stroke-dasharray: 400; stroke-dashoffset: 0; }}  /* 400 > path length */
.fp-draw {{ animation: fpDraw 2.2s ease-out .2s both; }}
.fp-draw2 {{ animation: fpDraw 3.4s ease-in-out .5s both; }}
.fp-rocket {{ animation: fpFade .5s ease 2.2s both, fpBob 2.8s ease-in-out 2.7s infinite; }}
.fp-flame {{ transform-box: fill-box; transform-origin: top center; animation: fpFlame .35s ease-in-out infinite alternate; }}
.fp-feather {{ animation: fpFade .6s ease 3.5s both, fpSway 4.5s ease-in-out 3.5s infinite; }}
@keyframes fpDraw {{ from {{ stroke-dashoffset: 400; }} to {{ stroke-dashoffset: 0; }} }}
@keyframes fpFade {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
@keyframes fpBob {{ 0%, 100% {{ transform: translateY(0); }} 50% {{ transform: translateY(-4px); }} }}
@keyframes fpFlame {{ from {{ transform: scaleY(0.7); }} to {{ transform: scaleY(1.15); }} }}
@keyframes fpSway {{ 0%, 100% {{ transform: rotate(-9deg) translateY(0); }} 50% {{ transform: rotate(9deg) translateY(3px); }} }}
/* charts fade in when redrawn */
.stPlotlyChart {{ animation: fp-fade .45s ease both; }}
@keyframes fp-fade {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: none; }} }}
.modebar-btn {{ border-radius: 6px; }}
@media (prefers-reduced-motion: reduce) {{
  .fp-draw, .fp-draw2 {{ animation: none; stroke-dashoffset: 0; }}
  .stPlotlyChart {{ animation: none; }}
  .fp-rocket, .fp-feather {{ animation: none; opacity: 1; }}
  .fp-flame {{ animation: none; }}
}}

/* cards */
.fp-card {{ background: linear-gradient(180deg, rgba(255,255,255,0.045), rgba(255,255,255,0.02));
            border: 1px solid {BORDER}; border-radius: 18px; }}
.fp-kpi {{ padding: 1.35rem 1.4rem 1.4rem 1.4rem; min-height: 18.5rem; position: relative; overflow: hidden; }}
.fp-kpi::before {{ content: ""; position: absolute; inset: 0 0 auto 0; height: 1px;
                   background: linear-gradient(90deg, transparent, rgba(255,176,32,0.55), transparent); }}
.fp-kpi-head {{ display: flex; align-items: center; gap: 0.7rem; }}
.fp-kpi-icon {{ width: 38px; height: 38px; border-radius: 11px; display: inline-flex;
                align-items: center; justify-content: center; color: #FFC56B;
                background: rgba(255,106,61,0.12); border: 1px solid rgba(255,176,32,0.25); }}
.fp-kpi-label {{ font-size: 0.78rem; font-weight: 600; letter-spacing: 0.07em;
                 text-transform: uppercase; color: {INK_2}; }}
.fp-kpi-value {{ font-family: {HEAD_FONT}; font-size: clamp(2.7rem, 3.8vw, 3.4rem); font-weight: 700;
                 line-height: 1.05; letter-spacing: -0.03em; margin: 1rem 0 0.2rem 0; }}
.fp-kpi-unit {{ white-space: nowrap; font-family: {TEXT_FONT}; font-size: 0.95rem; font-weight: 500; color: {INK_2};
                margin-left: 0.35rem; letter-spacing: 0; }}
.fp-kpi-headline {{ font-size: 1.08rem; font-weight: 600; color: {INK}; line-height: 1.4; margin-top: 0.7rem; }}
.fp-kpi-text {{ font-size: 0.85rem; color: {INK_2}; line-height: 1.55; margin-top: 0.7rem;
                padding-top: 0.7rem; border-top: 1px solid {BORDER}; }}
.fp-kpi-text b {{ color: {INK}; font-weight: 600; }}
.fp-kpi-extra {{ font-size: 0.85rem; line-height: 1.5; color: {INK}; margin-top: 0.8rem;
                 padding: 0.6rem 0.75rem; border-radius: 10px; background: rgba(255,176,32,0.07);
                 border-left: 2px solid {FUEL_B}; }}
.fp-caveat {{ color: {INK_3}; font-size: 0.88rem; margin: 0.9rem 0 0 0; }}

/* section titles and notes */
.fp-section {{ margin: 2.4rem 0 0.6rem 0; }}
.fp-section h3 {{ font-family: {HEAD_FONT}; font-size: 1.45rem; font-weight: 600; color: {INK};
                  margin: 0; padding: 0; }}
.fp-section p {{ color: {INK_2}; margin: 0.35rem 0 0 0; font-size: 0.98rem; max-width: 62rem;
                 line-height: 1.55; }}
.fp-section p b {{ color: {INK}; }}
.fp-note {{ border: 1px solid rgba(255,176,32,0.22); background: rgba(255,106,61,0.06);
            padding: 0.95rem 1.1rem; border-radius: 14px; color: {INK};
            font-size: 0.97rem; line-height: 1.6; margin: 0.8rem 0 1rem 0; }}
.fp-swatch {{ display: inline-block; width: 0.85rem; height: 3px; border-radius: 2px;
              vertical-align: middle; margin: 0 0.25rem 0.15rem 0.1rem; }}

/* how it works */
.fp-steps {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; margin-top: 0.4rem; }}
.fp-step {{ padding: 1.2rem 1.25rem; }}
.fp-step-top {{ display: flex; align-items: center; gap: 0.7rem; margin-bottom: 0.6rem; }}
.fp-step-n {{ font-family: {HEAD_FONT}; font-size: 0.85rem; font-weight: 700; color: {FUEL_B}; }}
.fp-step-icon {{ color: #FFC56B; display: inline-flex; }}
.fp-step h4 {{ font-size: 1.1rem; margin: 0; padding: 0; color: {INK}; }}
.fp-step p {{ color: {INK_2}; font-size: 0.93rem; line-height: 1.55; margin: 0; }}

/* footer */
.fp-footer {{ margin-top: 3.5rem; padding: 1.6rem 0 0.5rem 0; border-top: 1px solid {BORDER};
              display: grid; grid-template-columns: 1.1fr 1.6fr 1fr; gap: 1.5rem;
              color: {INK_2}; font-size: 0.9rem; line-height: 1.6; }}
.fp-footer h5 {{ font-family: {HEAD_FONT}; color: {INK}; font-size: 0.95rem; margin: 0 0 0.4rem 0; padding: 0; }}
.fp-footer a {{ color: #FFC56B !important; text-decoration: none; }}
.fp-footer a:hover {{ text-decoration: underline; }}

/* tabs, pills, tables */
.stTabs [data-baseweb="tab-list"] {{ gap: 0.4rem; border-bottom: 1px solid {BORDER}; overflow-x: auto; }}
.stTabs [data-baseweb="tab"] {{ font-size: 0.98rem; padding: 0.65rem 0.9rem; border-radius: 10px 10px 0 0; }}
.stTabs [data-baseweb="tab"][aria-selected="true"] {{ color: {INK}; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: linear-gradient(90deg, {FUEL_A}, {FUEL_B}); height: 3px; }}
[data-testid="stDataFrame"] {{ border: 1px solid {BORDER}; border-radius: 14px; overflow: hidden; }}
[data-testid="stExpander"] details {{ border-color: {BORDER}; border-radius: 14px; background: rgba(255,255,255,0.02); }}

/* phones */
@media (max-width: 900px) {{
  .fp-hero {{ grid-template-columns: 1fr; gap: 0.5rem; }}
  .fp-illu {{ max-width: 360px; margin: 0.4rem auto 0 auto; }}
  .fp-by {{ flex-basis: 100%; }}
  .fp-btn {{ padding: 0.55rem 0.9rem; font-size: 0.92rem; }}
  .fp-steps, .fp-footer {{ grid-template-columns: 1fr; }}
  .fp-kpi {{ min-height: 0; }}
  .block-container {{ padding-top: 1.2rem; padding-left: 1rem; padding-right: 1rem; }}
}}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------- HTML blocks
def hero(chip: str, subtitle: str, author: str, linkedin: str, github: str) -> None:
    st.markdown(
        '<div class="fp-hero"><div>'
        f'<span class="fp-chip"><i></i>{html.escape(chip)}</span>'
        '<h1 class="fp-title">Fuel<span class="fp-grad">Pass</span></h1>'
        f'<p class="fp-subtitle">{html.escape(subtitle)}</p>'
        f'<div class="fp-actions"><span class="fp-by">by <b>{html.escape(author)}</b></span>'
        '<span class="fp-btns">'
        f'<a class="fp-btn fp-linkedin" href="{html.escape(linkedin)}" target="_blank" '
        f'rel="noopener">{LINKEDIN_LOGO}LinkedIn</a>'
        f'<a class="fp-btn fp-github" href="{html.escape(github)}" target="_blank" '
        f'rel="noopener">{GITHUB_LOGO}GitHub</a></span></div>'
        f'</div><div>{HERO_SVG}</div></div>',
        unsafe_allow_html=True)


def kpi(icon: str, label: str, value: str, unit: str, headline: str, detail_html: str,
        extra_html: str = "") -> None:
    """Key-result card: big number, a short headline (max 12 words), smaller detail.
    detail_html is built by the app from numbers, not user input."""
    assert len(headline.split()) <= 12, headline
    st.markdown(
        f'<div class="fp-card fp-kpi"><div class="fp-kpi-head">'
        f'<span class="fp-kpi-icon">{ICONS[icon]}</span>'
        f'<span class="fp-kpi-label">{html.escape(label)}</span></div>'
        f'<div class="fp-kpi-value"><span class="fp-grad" style="white-space:nowrap">{html.escape(value)}</span>'
        f'<span class="fp-kpi-unit">{html.escape(unit)}</span></div>'
        f'<div class="fp-kpi-headline">{html.escape(headline)}</div>'
        f'<div class="fp-kpi-text">{detail_html}</div>'
        + (f'<div class="fp-kpi-extra">{extra_html}</div>' if extra_html else '')
        + '</div>',
        unsafe_allow_html=True)


def section(title: str, subtitle: str = "") -> None:
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    st.markdown(f'<div class="fp-section"><h3>{html.escape(title)}</h3>{sub}</div>',
                unsafe_allow_html=True)


def note(text_html: str) -> None:
    st.markdown(f'<div class="fp-note">{text_html}</div>', unsafe_allow_html=True)


def swatch(color: str) -> str:
    """Small coloured dash to name a line in the text (always next to its name)."""
    return f'<span class="fp-swatch" style="background:{color}"></span>'


def how_it_works(steps: list[tuple[str, str, str]]) -> None:
    """Three steps: (icon, title, text)."""
    cards = "".join(
        f'<div class="fp-card fp-step"><div class="fp-step-top">'
        f'<span class="fp-step-n">0{i}</span><span class="fp-step-icon">{ICONS[icon]}</span>'
        f'<h4>{html.escape(title)}</h4></div><p>{html.escape(text)}</p></div>'
        for i, (icon, title, text) in enumerate(steps, start=1))
    st.markdown(f'<div class="fp-steps">{cards}</div>', unsafe_allow_html=True)


def footer(author: str, linkedin: str, github: str, sources: str, updated: str,
           caveat: str) -> None:
    st.markdown(
        '<div class="fp-footer">'
        f'<div><h5>FuelPass</h5>by {html.escape(author)}<br>'
        f'<a href="{html.escape(linkedin)}" target="_blank" rel="noopener">LinkedIn</a> · '
        f'<a href="{html.escape(github)}" target="_blank" rel="noopener">GitHub</a></div>'
        f'<div><h5>Data sources</h5>{sources}</div>'
        f'<div><h5>Updated</h5>{html.escape(updated)}<br><br>{html.escape(caveat)}</div>'
        '</div>',
        unsafe_allow_html=True)
