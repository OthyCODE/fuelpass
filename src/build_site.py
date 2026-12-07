"""Build a static copy of the Streamlit app (folder site/) for Netlify.

Idea: we do NOT rewrite the analysis for the web. We run the same app/app.py with
a small stand-in for the `streamlit` module. Where Streamlit would draw in the
browser, the stand-in writes HTML: text blocks, alert boxes, tables with the same
column formats, widgets, and Plotly figures saved as JSON. Every number on the
static site therefore comes from the same lines of code as the app.

The app reads widgets (fuel, period, service, group, excise change, measure). We
run it once for every reachable combination of the widgets inside each tab, for
both fuels, and save each tab's content per state in site/data/<fuel>_<tab>.json.
site/app.js shows the state the reader picks and draws the charts with Plotly.js,
copied into site/ together with the fonts and the map outline, so the site needs
nothing from the internet.

Run:   .venv/bin/python src/build_site.py
Check: .venv/bin/python -m http.server 8000 -d site   ->  http://localhost:8000
"""
from __future__ import annotations

import html
import json
import re
import runpy
import shutil
import sys
import types
from pathlib import Path

import markdown as md_lib
import pandas as pd
import plotly
import plotly.io as pio
import requests
import streamlit as real_st  # only for st.column_config (plain helpers returning dicts)

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app" / "app.py"
SITE = ROOT / "site"
DATA = SITE / "data"
FUELS = ["gasolio", "benzina"]
GOOGLE_UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")  # asks Google for woff2
MAP_FILE = "world_110m.json"   # outline used by Plotly's geo map at default resolution


# ---------------------------------------------------------------- small helpers
def esc(text) -> str:
    return html.escape(str(text))


def icon_label(label: str) -> str:
    """':material/rocket_launch: Rockets' -> icon span + escaped text."""
    m = re.match(r"\s*:material/([a-z0-9_]+):\s*(.*)", label)
    if not m:
        return esc(label)
    ICONS_USED.add(m.group(1))
    return f'<span class="mi">{m.group(1)}</span>{esc(m.group(2))}'


def markdown(text: str) -> str:
    return md_lib.markdown(text, extensions=["tables", "sane_lists"])


def state_key(values: dict) -> str:
    """Same string as keyOf() in app.js: sorted [name, value] pairs, compact JSON."""
    return json.dumps(sorted(values.items()), separators=(",", ":"), ensure_ascii=False)


ICONS_USED: set[str] = set()
MEMO: dict = {}          # st.cache_data stand-in, shared across runs


# ---------------------------------------------------------------- page tree
class Box:
    """A container the app writes into: page, tab, column, expander."""

    def __init__(self, kind: str, **info):
        self.kind, self.info, self.items, self.figs = kind, info, [], []

    def __enter__(self):
        REC.stack.append(self)
        return self

    def __exit__(self, *exc):
        REC.stack.pop()

    def render(self) -> str:
        out = []
        for it in self.items:
            if isinstance(it, Box):
                out.append(it.render_box())
            else:
                out.append(it)
        return "".join(out)

    def render_box(self) -> str:
        inner = self.render()
        if self.kind == "cols":
            cols = "".join(c.render_box() for c in self.info["cols"])
            return f'<div class="st-cols gap-{self.info["gap"]}">{cols}</div>'
        if self.kind == "col":
            return f'<div class="st-col" style="flex:{self.info["weight"]} 1 0">{inner}</div>'
        if self.kind == "expander":
            return (f'<details class="st-expander"><summary>{icon_label(self.info["label"])}'
                    f'</summary><div class="st-block">{inner}</div></details>')
        return inner


class Recorder:
    def __init__(self, state: dict):
        self.state = state                 # requested widget values (strings)
        self.root = Box("root")
        self.stack = [self.root]
        self.tabs: list[Box] = []
        self.tab_labels: list[str] = []
        self.widgets: dict[str, dict] = {}  # widget id -> {tab, value}
        self.css: list[str] = []
        self.title = "FuelPass"

    def current(self) -> Box:
        return self.stack[-1]

    def tab_of_stack(self):
        for b in reversed(self.stack):
            if b.kind == "tab":
                return b
        return None

    def add(self, html_str: str) -> None:
        self.current().items.append(f'<div class="st-el">{html_str}</div>')


REC: Recorder


# ---------------------------------------------------------------- fake streamlit
def _widget(kind, label, options, format_func=None, default=None, key=None,
            help=None, label_visibility="visible", horizontal=False):
    wid = key or label
    options = list(options)
    fmt = format_func or str
    chosen = default
    if wid in REC.state:
        chosen = next((o for o in options if str(o) == REC.state[wid]), default)
    tab = REC.tab_of_stack()
    REC.widgets[wid] = {"tab": tab.info["i"] if tab else None, "value": str(chosen),
                        "options": [str(o) for o in options]}
    head = ""
    if label_visibility != "collapsed":
        tip = (f'<span class="st-help" tabindex="0" title="{esc(help)}">?</span>'
               if help else "")
        head = f'<div class="st-label">{icon_label(label)}{tip}</div>'
    glob = ' data-global="1"' if tab is None else ""
    if kind == "select":
        opts = "".join(f'<option value="{esc(o)}"{" selected" if o == chosen else ""}>'
                       f'{esc(fmt(o))}</option>' for o in options)
        body = f'<select class="st-select" aria-label="{esc(label)}">{opts}</select>'
    else:
        cls = "st-pill" if kind == "pills" else "st-radio-opt"
        body = "".join(
            f'<button type="button" class="{cls}{" active" if o == chosen else ""}" '
            f'data-v="{esc(o)}" aria-pressed="{"true" if o == chosen else "false"}">'
            f'{icon_label(fmt(o))}</button>' for o in options)
        body = f'<div class="st-{"pills" if kind == "pills" else "radio"}">{body}</div>'
    REC.add(f'<div class="st-widget" data-w="{esc(wid)}"{glob}>{head}{body}</div>')
    return chosen


def pills(label, options, format_func=None, default=None, key=None, label_visibility="visible", **_):
    return _widget("pills", label, options, format_func, default, key,
                   label_visibility=label_visibility)


def radio(label, options, index=0, format_func=None, key=None, help=None, horizontal=False, **_):
    options = list(options)
    return _widget("radio", label, options, format_func, options[index], key, help=help,
                   horizontal=horizontal)


def selectbox(label, options, index=0, format_func=None, key=None, help=None, **_):
    options = list(options)
    return _widget("select", label, options, format_func, options[index], key, help=help)


def markdown_el(body, unsafe_allow_html=False, **_):
    body = str(body)
    if body.lstrip().startswith("<style"):
        REC.css.append(body)
    elif unsafe_allow_html and body.lstrip().startswith("<"):
        REC.add(f'<div class="st-mdc">{body}</div>')
    else:
        REC.add(f'<div class="st-mdc st-md">{markdown(body)}</div>')


def caption(body, **_):
    REC.add(f'<div class="st-caption">{markdown(str(body))}</div>')


def _alert(kind):
    def show(body, icon=None, **_):
        ico = f'<span class="st-alert-icon">{esc(icon)}</span>' if icon else ""
        REC.add(f'<div class="st-alert st-alert-{kind}">{ico}<div>{markdown(str(body))}</div></div>')
    return show


def columns(spec, gap="small", **_):
    weights = [1] * spec if isinstance(spec, int) else list(spec)
    cols = [Box("col", weight=w) for w in weights]
    REC.current().items.append(Box("cols", cols=cols, gap=gap))
    return cols


def tabs(labels):
    REC.tab_labels = list(labels)
    REC.tabs = [Box("tab", i=i) for i in range(len(labels))]
    REC.root.items.append("<!--TABS-->")
    return REC.tabs


def expander(label, expanded=False, **_):
    box = Box("expander", label=label)
    REC.current().items.append(box)
    return box


def plotly_chart(fig, config=None, **_):
    spec = json.loads(pio.to_json(fig, validate=False))
    spec["layout"].pop("template", None)            # applied once in app.js
    tab = REC.tab_of_stack()
    owner = tab if tab is not None else REC.root
    owner.figs.append({"data": spec["data"], "layout": spec["layout"], "config": config or {}})
    REC.add(f'<div class="st-plot" data-fig="{len(owner.figs) - 1}"></div>')


def _cell(v, cfg) -> tuple[str, str]:
    """Return (displayed text, sort value) for one table cell, like st.dataframe."""
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return "", ""
    tc = cfg.get("type_config", {}) if isinstance(cfg, dict) else {}
    if tc.get("type") == "checkbox":
        return ('<span class="st-check on">✓</span>' if v else '<span class="st-check"></span>',
                str(int(bool(v))))
    if tc.get("type") == "date":
        d = pd.Timestamp(v)
        return d.strftime("%-d %b %Y"), d.strftime("%Y-%m-%d")
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        fmt = tc.get("format")
        if fmt:
            return esc(fmt % v), repr(float(v))
        if float(v).is_integer():
            return esc(int(v)), repr(float(v))
        return esc(f"{v:.4f}".rstrip("0").rstrip(".")), repr(float(v))
    return esc(v), str(v)


def dataframe(df, column_config=None, hide_index=True, **_):
    cfgs = column_config or {}
    head, rows = [], []
    numeric = {c: pd.api.types.is_numeric_dtype(df[c]) and
               (cfgs.get(c, {}) if isinstance(cfgs.get(c), dict) else {}).get(
                   "type_config", {}).get("type") != "checkbox" for c in df.columns}
    for c in df.columns:
        cfg = cfgs.get(c)
        label = cfg.get("label") if isinstance(cfg, dict) else (cfg or c)
        tip = cfg.get("help") if isinstance(cfg, dict) else None
        cls = ' class="num"' if numeric[c] else ""
        head.append(f'<th{cls} title="{esc(tip) if tip else ""}">{esc(label)}</th>')
    for r in df.itertuples(index=False):
        cells = []
        for c, v in zip(df.columns, r):
            text, sort = _cell(v, cfgs.get(c))
            cls = ' class="num"' if numeric[c] else ""
            cells.append(f'<td{cls} data-s="{esc(sort)}">{text}</td>')
        rows.append("<tr>" + "".join(cells) + "</tr>")
    REC.add('<div class="st-table"><table><thead><tr>' + "".join(head) +
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")


def cache_data(func=None, **_):
    def deco(f):
        def wrapper(*a, **k):
            key = (f.__qualname__, a, tuple(sorted(k.items())))
            if key not in MEMO:
                MEMO[key] = f(*a, **k)
            val = MEMO[key]
            return val.copy() if isinstance(val, pd.DataFrame) else val
        return wrapper
    return deco(func) if func else deco


def set_page_config(page_title=None, **_):
    if page_title:
        REC.title = page_title


def fake_streamlit() -> types.ModuleType:
    st = types.ModuleType("streamlit")
    st.__dict__.update(
        markdown=markdown_el, caption=caption, warning=_alert("warning"),
        success=_alert("success"), info=_alert("info"), error=_alert("error"),
        columns=columns, tabs=tabs, expander=expander, plotly_chart=plotly_chart,
        dataframe=dataframe, pills=pills, radio=radio, selectbox=selectbox,
        cache_data=cache_data, set_page_config=set_page_config,
        column_config=real_st.column_config)
    return st


def run_app(state: dict) -> Recorder:
    """Run app/app.py once with the given widget values; return what it wrote."""
    global REC
    REC = Recorder(state)
    sys.modules["streamlit"] = fake_streamlit()
    try:
        runpy.run_path(str(APP), run_name="fuelpass_app")
    finally:
        sys.modules["streamlit"] = real_st
    return REC


# ---------------------------------------------------------------- explore states
def explore(fuel: str):
    """Visit every reachable widget state of every tab for one fuel.

    For each tab we start from the default state and, for each widget of that tab
    and each of its options, run the app with that option. "alias" maps every
    requested combination to the state the app actually showed (some combinations
    are not possible, e.g. the Service choice only exists for the full period).
    """
    base = run_app({"fuel": fuel})
    out = []
    for t in range(len(base.tabs)):
        states, alias = {}, {}

        def store(rec):
            vals = {w: v["value"] for w, v in rec.widgets.items() if v["tab"] == t}
            key = state_key(vals)
            fresh = key not in states
            if fresh:
                states[key] = {"html": rec.tabs[t].render(), "figs": rec.tabs[t].figs}
            alias.setdefault(key, key)
            return key, vals, fresh

        default, vals, _ = store(base)
        queue = [(vals, base)]
        while queue:
            vals, rec = queue.pop()
            for w, info in rec.widgets.items():
                if info["tab"] != t:
                    continue
                for opt in info["options"]:
                    req = dict(vals, **{w: opt})
                    rkey = state_key(req)
                    if rkey in alias:
                        continue
                    new = run_app({"fuel": fuel, **req})
                    key, nvals, fresh = store(new)
                    alias[rkey] = key
                    if fresh:
                        queue.append((nvals, new))
        out.append({"default": default, "alias": alias, "states": states})
        print(f"  {fuel} · tab {t}: {len(states)} states")
    return base, out


# ---------------------------------------------------------------- static assets
def download(url: str, dest: Path, headers=None) -> None:
    """Fetch a file once; reruns keep the copy already on disk."""
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = requests.get(url, headers=headers or {}, timeout=60)
    r.raise_for_status()
    dest.write_bytes(r.content)


def build_fonts() -> None:
    """Inter, Space Grotesk and the Material Symbols icons the app uses, served locally."""
    fonts = SITE / "fonts"
    css_out, names = [], {}
    families = [
        "family=Inter:wght@400;500;600;700",
        "family=Space+Grotesk:wght@500;600;700",
        "family=Material+Symbols+Rounded&icon_names=" + ",".join(sorted(ICONS_USED)),
    ]
    for fam in families:
        css = requests.get(f"https://fonts.googleapis.com/css2?{fam}&display=swap",
                           headers={"User-Agent": GOOGLE_UA}, timeout=60).text
        blocks = re.findall(r"(/\*\s*([a-z-]+)\s*\*/\s*)?(@font-face\s*{[^}]*})", css)
        for _, subset, block in blocks:
            if subset and subset not in ("latin", "latin-ext"):
                continue                       # Cyrillic, Greek, Vietnamese... not needed
            url = re.search(r"url\((https://[^)]+)\)", block).group(1)
            family = re.search(r"font-family:\s*'([^']+)'", block).group(1)
            # one variable file serves several weights: keep one copy per URL
            name = names.setdefault(url, f"{family.replace(' ', '')}-{subset or 'all'}.woff2")
            download(url, fonts / name)
            css_out.append(block.replace(url, f"fonts/{name}"))
    (SITE / "fonts.css").write_text("\n".join(css_out), encoding="utf-8")


def build_static_files() -> None:
    plotly_js = Path(plotly.__file__).parent / "package_data" / "plotly.min.js"
    shutil.copyfile(plotly_js, SITE / "plotly.min.js")
    for name in ("site.css", "app.js"):            # hand-written, kept in src/site_assets/
        shutil.copyfile(ROOT / "src" / "site_assets" / name, SITE / name)
    download(f"https://cdn.plot.ly/un/{MAP_FILE}", SITE / "topojson" / MAP_FILE)


# ---------------------------------------------------------------- page
def build_index(base: Recorder, template: dict, reset: list) -> None:
    tabs_bar = "".join(
        f'<button type="button" role="tab" class="st-tab{" active" if i == 0 else ""}" '
        f'data-tab="{i}" aria-selected="{"true" if i == 0 else "false"}">{icon_label(lab)}</button>'
        for i, lab in enumerate(base.tab_labels))
    panels = "".join(
        f'<div class="st-panel st-block" role="tabpanel" data-tab="{i}"{"" if i == 0 else " hidden"}>'
        '<div class="st-loading">Loading…</div></div>' for i in range(len(base.tab_labels)))
    body = base.root.render().replace(
        "<!--TABS-->",
        f'<div class="st-el"><div class="st-tabs" role="tablist">{tabs_bar}</div>{panels}</div>')
    favicon = ("data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'>"
               "<text y='.9em' font-size='90'>⛽</text></svg>")
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(base.title)}</title>
<meta name="description" content="How fast Italian pump prices follow oil costs up and down, and how much of each excise change reaches drivers. Daily prices of ~22,000 stations, 2022–2026.">
<link rel="icon" href="{favicon}">
<link rel="stylesheet" href="fonts.css">
<link rel="stylesheet" href="site.css">
{"".join(base.css)}
<script src="plotly.min.js" defer></script>
<script src="app.js" defer></script>
</head>
<body>
<div class="stApp"><main class="block-container st-block" data-testid="stMain">
{body}
</main></div>
<script id="fp-config" type="application/json">{json.dumps({"fuel": FUELS[0], "template": template, "tabs": len(base.tab_labels), "resetOnFuel": reset})}</script>
</body>
</html>
"""
    (SITE / "index.html").write_text(page, encoding="utf-8")


def main() -> None:
    SITE.mkdir(exist_ok=True)
    if DATA.exists():
        shutil.rmtree(DATA)
    DATA.mkdir()
    sys.path.insert(0, str(APP.parent))
    base, widget_options = None, {}
    for fuel in FUELS:
        print(f"Running the app for every state ({fuel})…")
        rec, tabs_out = explore(fuel)
        if fuel == FUELS[0]:
            base = rec
        widget_options[fuel] = {w: v["options"] for w, v in rec.widgets.items()}
        for t, content in enumerate(tabs_out):
            (DATA / f"{fuel}_{t}.json").write_text(
                json.dumps(content, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # Streamlit resets a widget when its options change: on a fuel switch the site
    # does the same for widgets whose options differ between fuels (excise change).
    a, b = (widget_options[f] for f in FUELS)
    reset = sorted(w for w in a if w != "fuel" and a.get(w) != b.get(w))
    template = pio.templates["fuelpass_dark"].to_plotly_json()
    build_index(base, template, reset)
    build_static_files()
    build_fonts()
    size = sum(p.stat().st_size for p in SITE.rglob("*") if p.is_file()) / 1e6
    print(f"Done: {SITE} ({size:.1f} MB). Icons: {', '.join(sorted(ICONS_USED))}")


if __name__ == "__main__":
    main()
