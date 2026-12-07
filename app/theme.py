"""Visual style of the FuelPass app: colours, Plotly template, CSS and small HTML blocks.

Colours follow one rule: the same thing always has the same colour.
The categorical order (blue, orange, aqua, violet) was checked with a
colour-blindness validator: the first three stay distinct for all readers.
Orange and aqua have low contrast on white, so every chart has a legend and a
table next to it.
"""

import html

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ---------------------------------------------------------------- colours
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
INK, INK_2, INK_3 = "#191919", "#666666", "#8c8c8c"   # text: primary, secondary, muted
GRID, AXIS, SURFACE, PAGE = "#ececec", "#c2c2c2", "#ffffff", "#f7f8fa"
BORDER = "rgba(11,11,11,0.10)"

# fixed meaning of each colour
COLOR = {
    "pump": BLUE, "net": ORANGE, "brent": AQUA,           # price levels
    "increase": ORANGE, "decrease": BLUE, "asymmetry": VIOLET,
    "grezzo": BLUE, "corretto": ORANGE, "did": AQUA,       # excise methods
    "prodotto": ORANGE,                                    # refined-product cost
    "ours": BLUE, "official": ORANGE,                      # validation
}
# diverging scale for the province map: faster increases (red) vs faster decreases (blue)
DIVERGING = [[0.0, "#1757ac"], [0.5, "#efefef"], [1.0, "#dc3c3d"]]

FONT = '"Source Sans Pro", "Source Sans 3", system-ui, -apple-system, "Segoe UI", sans-serif'


def rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


# ---------------------------------------------------------------- Plotly template
def register_template() -> None:
    """One template for every chart: thin lines, light grid, legend on top."""
    axis = dict(linecolor=AXIS, tickcolor=AXIS, ticks="outside", ticklen=4,
                zeroline=False, title_font=dict(size=12, color=INK_2),
                tickfont=dict(size=12, color=INK_2), automargin=True)
    pio.templates["fuelpass"] = go.layout.Template(
        layout=go.Layout(
            font=dict(family=FONT, size=13, color=INK_2),
            paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
            colorway=[BLUE, ORANGE, AQUA, VIOLET],
            margin=dict(l=8, r=16, t=40, b=8),
            xaxis=dict(axis, showgrid=False, showline=True),
            yaxis=dict(axis, showgrid=True, gridcolor=GRID, gridwidth=1,
                       showline=False, ticks=""),
            legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0,
                        font=dict(size=12, color=INK_2), bgcolor="rgba(0,0,0,0)",
                        itemclick="toggleothers"),
            hoverlabel=dict(bgcolor=SURFACE, bordercolor=BORDER,
                            font=dict(family=FONT, size=12, color=INK)),
            barcornerradius=4,
        ),
        data=dict(scatter=[go.Scatter(line=dict(width=2))]),
    )
    pio.templates.default = "fuelpass"


def show(fig: go.Figure) -> None:
    """Draw a Plotly figure with our template (not Streamlit's) and no toolbar."""
    st.plotly_chart(fig, width="stretch", theme=None,
                    config={"displayModeBar": False, "displaylogo": False})


def ref_line(fig: go.Figure, y: float | None = None, x=None, label: str = "") -> None:
    """Hairline reference line (zero, full pass-through, a policy date)."""
    common = dict(line=dict(color=INK_3, width=1), annotation_text=label,
                  annotation_font=dict(size=11, color=INK_2))
    if y is not None:
        fig.add_hline(y=y, annotation_position="top left", **common)
    else:
        fig.add_vline(x=x, annotation_position="top right", **common)


# ---------------------------------------------------------------- CSS
CSS = f"""
<style>
.block-container {{ max-width: 1240px; padding-top: 2.2rem; padding-bottom: 4rem; }}
h1, h2, h3 {{ letter-spacing: -0.01em; }}

/* header */
.fp-hero {{ padding: 0.4rem 0 1.4rem 0; border-bottom: 1px solid {BORDER}; margin-bottom: 1.2rem; }}
.fp-eyebrow {{ color: {BLUE}; font-weight: 600; font-size: 0.82rem; letter-spacing: 0.08em;
               text-transform: uppercase; margin-bottom: 0.35rem; }}
.fp-title {{ font-size: 2.9rem; font-weight: 700; color: {INK}; line-height: 1.05; margin: 0; }}
.fp-subtitle {{ font-size: 1.15rem; color: {INK_2}; margin: 0.6rem 0 0.9rem 0; max-width: 52rem; }}
.fp-byline {{ display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem;
              color: {INK_2}; font-size: 0.95rem; }}
.fp-byline b {{ color: {INK}; }}
.fp-pill {{ display: inline-flex; align-items: center; gap: 0.35rem; padding: 0.22rem 0.75rem;
            border: 1px solid {BORDER}; border-radius: 999px; background: {SURFACE};
            color: {INK} !important; text-decoration: none !important; font-size: 0.88rem;
            transition: border-color .15s, background .15s; }}
.fp-pill:hover {{ border-color: {BLUE}; background: {rgba(BLUE, 0.06)}; }}

/* key-result cards */
.fp-kpi {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 14px;
           padding: 1.1rem 1.2rem 1.15rem 1.2rem; min-height: 15.5rem;
           box-shadow: 0 1px 2px rgba(16,24,40,0.04); }}
.fp-kpi-label {{ font-size: 0.78rem; font-weight: 600; letter-spacing: 0.06em;
                 text-transform: uppercase; color: {INK_2}; }}
.fp-kpi-value {{ font-size: 2.25rem; font-weight: 700; color: {INK}; line-height: 1.15;
                 margin: 0.35rem 0 0.15rem 0; }}
.fp-kpi-unit {{ font-size: 0.95rem; font-weight: 500; color: {INK_2}; margin-left: 0.25rem; }}
.fp-kpi-text {{ font-size: 0.93rem; color: {INK_2}; line-height: 1.45; margin-top: 0.45rem; }}
.fp-kpi-text b {{ color: {INK}; font-weight: 600; }}

/* section titles and notes */
.fp-section {{ margin: 1.9rem 0 0.4rem 0; }}
.fp-section h3 {{ font-size: 1.3rem; font-weight: 650; color: {INK}; margin: 0; padding: 0; }}
.fp-section p {{ color: {INK_2}; margin: 0.25rem 0 0 0; font-size: 0.97rem; max-width: 60rem; }}
.fp-note {{ border-left: 3px solid {BLUE}; background: {rgba(BLUE, 0.05)};
            padding: 0.8rem 1rem; border-radius: 0 10px 10px 0; color: {INK};
            font-size: 0.97rem; line-height: 1.5; margin: 0.6rem 0 1rem 0; }}
.fp-swatch {{ display: inline-block; width: 0.8rem; height: 3px; border-radius: 2px;
              vertical-align: middle; margin: 0 0.25rem 0.15rem 0.1rem; }}

/* tabs */
.stTabs [data-baseweb="tab-list"] {{ gap: 1.6rem; border-bottom: 1px solid {BORDER}; }}
.stTabs [data-baseweb="tab"] {{ font-size: 1rem; padding: 0.6rem 0.1rem; }}

/* sidebar text */
section[data-testid="stSidebar"] .fp-side {{ font-size: 0.92rem; color: {INK_2}; line-height: 1.5; }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------- HTML blocks
def hero(eyebrow: str, title: str, subtitle: str, author: str, links: dict) -> None:
    pills = "".join(f'<a class="fp-pill" href="{html.escape(url)}" target="_blank">'
                    f'{html.escape(name)} ↗</a>' for name, url in links.items())
    st.markdown(
        f'<div class="fp-hero"><div class="fp-eyebrow">{html.escape(eyebrow)}</div>'
        f'<h1 class="fp-title">{html.escape(title)}</h1>'
        f'<p class="fp-subtitle">{html.escape(subtitle)}</p>'
        f'<div class="fp-byline">by <b>{html.escape(author)}</b>{pills}</div></div>',
        unsafe_allow_html=True)


def kpi(label: str, value: str, unit: str, text_html: str) -> None:
    """Key-result card. text_html is built by the app from numbers, not user input."""
    st.markdown(
        f'<div class="fp-kpi"><div class="fp-kpi-label">{html.escape(label)}</div>'
        f'<div class="fp-kpi-value">{html.escape(value)}'
        f'<span class="fp-kpi-unit">{html.escape(unit)}</span></div>'
        f'<div class="fp-kpi-text">{text_html}</div></div>',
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
