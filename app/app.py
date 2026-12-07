"""FuelPass – Streamlit app.

Reads only the small result files in outputs/, so it runs without the raw data.
Run from the project root:  streamlit run app/app.py
Visual style (colours, chart template, CSS): app/theme.py and .streamlit/config.toml
"""

import importlib
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import theme as th

# Streamlit Cloud re-runs this script after a push but keeps imported modules in
# memory: reload the theme so style changes appear without a manual reboot.
th = importlib.reload(th)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
FUEL_LABEL = {"benzina": "Petrol", "gasolio": "Diesel"}
METHOD_LABEL = {"grezzo": "Raw", "corretto": "Cost-adjusted",
                "did": "Difference-in-differences"}

st.set_page_config(page_title="FuelPass · Italian fuel prices", page_icon="⛽",
                   layout="wide")
th.register_template()
th.inject_css()


@st.cache_data
def load_csv(rel: str, dates: tuple = ()) -> pd.DataFrame:
    return pd.read_csv(OUT / rel, parse_dates=list(dates), keep_default_na=False,
                       na_values=[""])


@st.cache_data
def load_parquet(rel: str) -> pd.DataFrame:
    return pd.read_parquet(OUT / rel)


def cents(x: float) -> str:
    return f"{x * 100:+.2f} c"


def interval_text(lo: float, hi: float) -> str:
    """Plain-language reading of a 95% interval."""
    return ("clearly above zero" if lo > 0 else
            "clearly below zero" if hi < 0 else "not distinguishable from zero")


def num(label: str, fmt: str = "%.2f", help: str | None = None):
    return st.column_config.NumberColumn(label, format=fmt, help=help)


PCT_FORMAT = "%.0f%%"


def pct(label: str, help: str | None = None):
    """Share column (0.95 in the data) shown as a whole percentage (95%)."""
    return st.column_config.NumberColumn(label, format=PCT_FORMAT, help=help)


def date_col(label: str = "Date"):
    return st.column_config.DateColumn(label, format="D MMM YYYY")


def table(df: pd.DataFrame, config: dict) -> None:
    """Show only the configured columns, with readable names and formats."""
    out = df[list(config)].copy()
    for col, cfg in config.items():
        if isinstance(cfg, dict) and cfg.get("type_config", {}).get("format") == PCT_FORMAT:
            out[col] = out[col] * 100
    st.dataframe(out, column_config=config, hide_index=True, width="stretch")


# ---------------------------------------------------------------- header
LINKEDIN = "https://www.linkedin.com/in/othman-niass"
GITHUB = "https://github.com/OthyCODE/fuelpass"
LAST_UPDATE = "7 December 2026"      # date of the last analysis run

th.hero(
    chip="Italian fuel prices · 2022–2026",
    subtitle="How fast do Italian pump prices follow oil costs up and down, and how much "
             "of each excise change reaches drivers? Daily prices of ~22,000 stations, "
             "January 2022 – September 2026 (MIMIT open data).",
    author="Othman Niass", linkedin=LINKEDIN, github=GITHUB)

FUEL_PILL = {"benzina": ":material/local_gas_station: Petrol",
             "gasolio": ":material/local_shipping: Diesel"}
fuel = st.pills("Fuel", list(FUEL_PILL), format_func=FUEL_PILL.get, default="gasolio",
                key="fuel", label_visibility="collapsed") or "gasolio"

tabs = st.tabs([":material/space_dashboard: Overview",
                ":material/rocket_launch: Rockets & feathers",
                ":material/receipt_long: Excise changes",
                ":material/signpost: Price sign 2023",
                ":material/verified: Data quality",
                ":material/menu_book: Method & limits"])

# ---------------------------------------------------------------- Overview
with tabs[0]:
    th.section(f"Key results · {FUEL_LABEL[fuel].lower()}",
               "Three questions, three numbers. Switch fuel with the selector above.")
    k1, k2, k3 = st.columns(3, gap="medium")

    # 1. Rockets and feathers: national self-service asymmetry after 7 days
    rf = load_csv("rockets_feathers/sintesi.csv")
    nat = rf[(rf["gruppo"] == "Italia") & (rf["carburante"] == fuel)
             & (rf["modalita"] == "self")].set_index("tipo_gruppo")
    full, calm = nat.loc["nazionale"], nat.loc["nazionale 2023-2025"]
    # robustness: same model with the refined-product price (EIA) as cost
    rob = load_csv("rockets_feathers/robustezza_costo.csv")
    rob = rob[(rob["carburante"] == fuel) & (rob["periodo"] == "2022-2026")]
    rob = rob.set_index("costo")["asimmetria_7g"]
    shrink = 1 - rob["prodotto"] / rob["brent"]
    change = f"({rob['brent']:+.2f} → {rob['prodotto']:+.2f})"
    robust_line = (
        "With refined-product prices instead of crude oil, the gap shrinks by about "
        f"<b>{round(shrink * 20) * 5:.0f}%</b> {change}: most of it is refining margins."
        if shrink >= 0.5 else
        "With refined-product prices instead of crude oil, the gap changes little "
        f"{change}: refining margins explain only a small part of it.")
    with k1:
        th.kpi("updown", "Rockets & feathers · 2022–2026", f"{full['asimmetria_7g']:+.2f}",
               "cents",
               "Oil-cost rises reached prices faster than falls."
               if full["asimmetria_7g_lo"] > 0 else
               "No clear gap between oil-cost rises and falls.",
               f"After 7 days, a 1-cent rise in crude oil has moved the price before "
               f"taxes <b>{full['asimmetria_7g']:.2f} cents more</b> than a 1-cent fall "
               f"({interval_text(full['asimmetria_7g_lo'], full['asimmetria_7g_hi'])}). "
               f"Calmer 2023–2025: {calm['asimmetria_7g']:+.2f}, "
               f"{interval_text(calm['asimmetria_7g_lo'], calm['asimmetria_7g_hi'])}.",
               robust_line)

    # 2. Excise: largest change that passes the pre-trend check
    ex = load_csv("accise/sintesi.csv", ("data_evento",))
    ok = ex[(ex["carburante"] == fuel) & ex["supera_controllo"] & ex["k7"].notna()]
    top_day = ok.loc[ok["delta_tassa"].abs().idxmax(), "data_evento"]
    top = ok[ok["data_evento"] == top_day]
    lo7, hi7 = top["k7"].min(), top["k7"].max()
    with k2:
        th.kpi("percent", "Excise changes", f"{lo7:.0%}–{hi7:.0%}" if hi7 - lo7 >= 0.005
               else f"{lo7:.0%}", "",
               f"of the {top_day:%-d %b %Y} tax change passed on in 7 days.",
               f"Share of the <b>{top['delta_tassa'].iloc[0] * 100:+.1f}-cent</b> tax change of "
               f"{top_day:%-d %B %Y} reached the pump within 7 days: the largest change "
               "that passes the pre-trend check. The big cuts of 2022 and 2026 fail it "
               "and are shown with caution.")

    # 3. Average-price sign: change in price dispersion, two time windows
    cm = load_csv("cartello/modelli.csv")
    cm = cm[(cm["modello"] == "serie storica nazionale") & (cm["carburante"] == fuel)
            & (cm["variabile"] == "sd_cent")].set_index("finestra")["coef_post"]
    with k3:
        th.kpi("sign", "Average-price sign · Aug 2023", "Not robust", "",
               "The estimated effect changes a lot with the time window.",
               "Change in price dispersion inside provinces after the sign: "
               f"<b>{cm['6 mesi']:+.2f} cents</b> comparing ±6 months, "
               f"<b>{cm['12 mesi']:+.2f} cents</b> comparing ±12 months. The result "
               "depends on the window chosen.")
    st.markdown('<p class="fp-caveat">An asymmetry is not proof of collusion: inventories, '
                "local competition, search costs of drivers or costs outside the model can "
                "produce the same pattern. The data show patterns; they do not identify "
                "their cause.</p>", unsafe_allow_html=True)

    th.section("Pump price, net price and crude oil",
               "National daily average of self-service prices, euro per litre.")
    s = load_parquet("rockets_feathers/serie_nazionali_self.parquet")
    s = s[s["carburante"] == fuel]
    fig = go.Figure()
    for col, name, key in [("prezzo", "Pump price (self)", "pump"),
                           ("p", "Net price (no excise, no VAT)", "net"),
                           ("c", "Brent crude", "brent")]:
        fig.add_scatter(x=s["data"], y=s[col], name=name,
                        line=dict(color=th.COLOR[key], width=2),
                        hovertemplate="%{y:.3f} €/l")
    fig.update_layout(height=470, hovermode="x unified",
                      yaxis=dict(title="euro per litre", tickformat=".2f"))
    th.chart(fig, unit="€/l")
    th.note(
        f"<b>What to look at:</b> the gap between the {th.swatch(th.COLOR['net'])}orange "
        f"line (net price) and the {th.swatch(th.COLOR['brent'])}teal line (crude oil) is "
        "the margin for refining, transport and retail. It widened in 2022, especially "
        "for diesel, which is where most of the asymmetry comes from. The sudden drops of "
        f"the {th.swatch(th.COLOR['pump'])}blue line in March 2022 and March 2026 are the "
        "excise cuts.")
    st.caption("Prices communicated in the last 8 days. Net price = price / 1.22 − excise "
               "duty of the day.")

    th.section("How it works", "From 160 million raw price rows to three numbers.")
    th.how_it_works([
        ("data", "Data",
         "Daily prices of ~22,000 stations from MIMIT open data, 2022–2026, cleaned one "
         "quarter at a time, plus Brent, the EUR/USD rate and the excise duty of each day."),
        ("model", "Model",
         "An error-correction model compares price reactions to cost increases and "
         "decreases; an event study follows the same stations around each excise change; "
         "dispersion is compared before and after the 2023 sign."),
        ("results", "Results",
         "Asymmetries with 95% intervals, pass-through with a pre-trend check, and every "
         "series validated against MIMIT and the EU Weekly Oil Bulletin."),
    ])

# ---------------------------------------------------------------- Rockets & feathers
with tabs[1]:
    crf = load_csv("rockets_feathers/crf.csv")
    syn = load_csv("rockets_feathers/sintesi.csv")
    c_period, c_mode = st.columns([3, 2])
    with c_period:
        period = st.radio("Period", ["full", "calm"], horizontal=True,
                          format_func={"full": "Jan 2022 – Sep 2026",
                                       "calm": "2023 – 2025 only"}.get,
                          help="2023–2025 leaves out the 2022 energy crisis and the "
                               "2026 excise cuts.")
    suffix = "" if period == "full" else " 2023-2025"
    with c_mode:
        if period == "full":
            mode = st.radio("Service", ["self", "servito"], horizontal=True,
                            format_func={"self": "Self service", "servito": "Served"}.get)
        else:
            mode = "self"
    nat = crf[(crf["tipo_gruppo"] == "nazionale" + suffix) & (crf["carburante"] == fuel)
              & (crf["modalita"] == mode)]
    row = syn[(syn["tipo_gruppo"] == "nazionale" + suffix) & (syn["carburante"] == fuel)
              & (syn["modalita"] == mode)].iloc[0]

    th.section("How the price reacts to a 1-cent change in cost",
               f"After 7 days the net price has moved <b>{row.risposta_aumento_7g:.2f} "
               f"cents</b> for each cent of cost increase and <b>{row.risposta_calo_7g:.2f} "
               f"cents</b> for each cent of decrease. Difference <b>{row.asimmetria_7g:+.2f}"
               f"</b> (95% interval {row.asimmetria_7g_lo:+.2f} to "
               f"{row.asimmetria_7g_hi:+.2f}).")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        fig = go.Figure()
        fig.add_scatter(x=nat["giorno"], y=nat["risposta_aumento"],
                        name="After a cost increase",
                        line=dict(color=th.COLOR["increase"]),
                        hovertemplate="day %{x}: %{y:.2f} c")
        fig.add_scatter(x=nat["giorno"], y=nat["risposta_calo"],
                        name="After a cost decrease (sign flipped)",
                        line=dict(color=th.COLOR["decrease"]),
                        hovertemplate="day %{x}: %{y:.2f} c")
        fig.update_layout(height=400, hovermode="x unified",
                          xaxis_title="days after the change",
                          yaxis_title="cumulative response (cents)")
        th.chart(fig, unit="cents")
    with c2:
        col = th.COLOR["asymmetry"]
        fig = go.Figure()
        fig.add_scatter(x=nat["giorno"], y=nat["asimmetria_hi"], line=dict(width=0),
                        showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=nat["giorno"], y=nat["asimmetria_lo"], line=dict(width=0),
                        fill="tonexty", fillcolor=th.rgba(col, 0.14), name="95% interval",
                        hoverinfo="skip")
        fig.add_scatter(x=nat["giorno"], y=nat["asimmetria"], name="Increase − decrease",
                        line=dict(color=col), hovertemplate="day %{x}: %{y:+.2f} c")
        th.ref_line(fig, y=0)
        fig.update_layout(height=400, hovermode="x unified",
                          xaxis_title="days after the change",
                          yaxis_title="asymmetry (cents per cent of cost)")
        th.chart(fig, unit="cents", fmt="+.2f")
    th.note(
        "Over the whole period the data show a clear asymmetry for diesel at 7 days. On "
        "2023–2025 alone it is small and not distinguishable from zero, for both fuels and "
        "every brand. It therefore comes from the crisis years, when wholesale diesel "
        "prices moved very differently from crude oil. This is one plausible explanation, "
        "not a proof of any conduct.")

    th.section("Robustness: refined-product cost instead of crude oil",
               "Same national model (self service), with the cost measured by Brent or by "
               "the EIA New York Harbor spot price of the same refined product, which "
               "includes the refining margin.")
    rob = load_csv("rockets_feathers/robustezza_costo.csv")
    r = rob[rob["carburante"] == fuel].copy()
    cost_label = {"brent": "Brent crude", "prodotto": "NY Harbor gasoline / diesel"}
    period_order = ["2022", "2022-2026", "2023-2025", "2026"]
    fig = go.Figure()
    for key, label in cost_label.items():
        g = r[r["costo"] == key].set_index("periodo").loc[period_order].reset_index()
        color = th.COLOR["brent" if key == "brent" else "prodotto"]
        fig.add_scatter(
            x=g["periodo"], y=g["asimmetria_7g"], mode="markers", name=label,
            marker=dict(size=11, color=color, line=dict(color=th.BG, width=2)),
            error_y=dict(type="data", symmetric=False, color=th.rgba(color, 0.55),
                         thickness=2, width=0,
                         array=g["asimmetria_7g_hi"] - g["asimmetria_7g"],
                         arrayminus=g["asimmetria_7g"] - g["asimmetria_7g_lo"]),
            hovertemplate="%{x}: %{y:+.2f}<extra>" + label + "</extra>")
    th.ref_line(fig, y=0)
    fig.update_layout(height=380, scattermode="group", scattergap=0.6,
                      yaxis_title="asymmetry at 7 days",
                      xaxis=dict(type="category", title=None,
                                 categoryorder="array", categoryarray=period_order))
    th.chart(fig)
    r["costo"] = r["costo"].map(cost_label)
    table(r, {"costo": "Cost", "periodo": "Period",
              "risposta_aumento_7g": num("Increase, 7d", help="Response to a 1-cent cost increase after 7 days"),
              "risposta_calo_7g": num("Decrease, 7d", help="Response to a 1-cent cost decrease after 7 days"),
              "asimmetria_7g": num("Asymmetry, 7d", "%+.2f"),
              "asimmetria_7g_lo": num("95% low", "%+.2f"),
              "asimmetria_7g_hi": num("95% high", "%+.2f"),
              "asimmetria_14g": num("Asymmetry, 14d", "%+.2f")})
    st.caption("New York is not the Mediterranean market that supplies Italy (Platts "
               "prices are not free), so this cost is a proxy too.")

    th.section("By group", "Self service, asymmetry 7 days after the change, with 95% "
                           "intervals.")
    kinds = ["marchio", "strada", "provincia"] if period == "full" else ["marchio"]
    kind = st.pills("Group", kinds,
                                format_func={"marchio": "Brand", "strada": "Road type",
                                             "provincia": "Province"}.get,
                                default="marchio", key="group") or "marchio"
    g = syn[(syn["tipo_gruppo"] == kind + suffix) & (syn["carburante"] == fuel)].copy()
    if kind == "provincia":
        cen = load_csv("rockets_feathers/province_centroidi.csv")
        g = g.merge(cen, left_on="gruppo", right_on="sigla", how="left")
        gm = g.dropna(subset=["lat"])
        lim = float(gm["asimmetria_7g"].abs().max())
        fig = go.Figure(go.Scattergeo(
            lat=gm["lat"], lon=gm["lon"], text=gm["provincia"],
            customdata=gm[["asimmetria_7g_lo", "asimmetria_7g_hi"]],
            marker=dict(size=12, color=gm["asimmetria_7g"], colorscale=th.DIVERGING,
                        cmin=-lim, cmax=lim, line=dict(color=th.BG, width=1),
                        colorbar=dict(title=dict(text="asymmetry", side="right"),
                                      thickness=10, len=0.7, outlinewidth=0)),
            hovertemplate="<b>%{text}</b><br>asymmetry %{marker.color:+.2f}"
                          "<br>95%: %{customdata[0]:+.2f} to %{customdata[1]:+.2f}"
                          "<extra></extra>"))
        fig.update_geos(fitbounds="locations", showcountries=True, showcoastlines=True,
                        projection_type="mercator")
        fig.update_layout(height=620, margin=dict(l=0, r=0, t=10, b=0))
        th.chart(fig)
        st.caption("One dot per province (mean position of its stations), whole period. "
                   "Orange: increases passed on faster than decreases. Province estimates "
                   "are noisy: check the intervals in the table before comparing two "
                   "provinces.")
    g = g.sort_values("asimmetria_7g")
    color = th.COLOR["asymmetry"]
    fig = go.Figure(go.Scatter(
        x=g["asimmetria_7g"], y=g["gruppo"].astype(str), mode="markers",
        marker=dict(size=10, color=color, line=dict(color=th.BG, width=2)),
        error_x=dict(type="data", symmetric=False, color=th.rgba(color, 0.45),
                     thickness=2, width=0,
                     array=g["asimmetria_7g_hi"] - g["asimmetria_7g"],
                     arrayminus=g["asimmetria_7g"] - g["asimmetria_7g_lo"]),
        hovertemplate="<b>%{y}</b>: %{x:+.2f}<extra></extra>"))
    th.ref_line(fig, x=0)
    # top margin keeps the top axis title clear of the chart toolbar on phones
    fig.update_layout(height=max(320, 24 * len(g) + 110), showlegend=False,
                      margin=dict(t=100),
                      xaxis=dict(title="asymmetry at 7 days (cents per cent of cost)",
                                 showgrid=True, gridcolor=th.GRID, side="top"),
                      yaxis=dict(showgrid=False, title=None))
    th.chart(fig)
    table(g, {"gruppo": "Group",
              "risposta_aumento_7g": num("Response to increase"),
              "risposta_calo_7g": num("Response to decrease"),
              "asimmetria_7g": num("Asymmetry", "%+.2f"),
              "asimmetria_7g_lo": num("95% low", "%+.2f"),
              "asimmetria_7g_hi": num("95% high", "%+.2f"),
              "p_value_wald_7g": num("p-value", "%.3f"),
              "distributori_medi": num("Stations (avg.)", "%.0f")})

# ---------------------------------------------------------------- Excise changes
with tabs[2]:
    ev = load_csv("accise/eventi.csv", ("data",))
    pt = load_csv("accise/passthrough.csv", ("data_evento",))
    syn = load_csv("accise/sintesi.csv", ("data_evento",))
    pre = load_csv("accise/pretrend.csv", ("data_evento",))
    ev_f = ev[ev["carburante"] == fuel]
    # options are plain date strings: widgets handle them more reliably than Timestamps
    labels = {str(d.date()): f"{d:%-d %b %Y}  ·  {cents(t)} tax incl. VAT"
              for d, t in zip(ev_f["data"], ev_f["delta_tassa"])}
    day = pd.Timestamp(st.selectbox("Excise change", list(labels), format_func=labels.get,
                                    index=len(labels) - 1))
    e = pt[(pt["data_evento"] == day) & (pt["carburante"] == fuel)]
    sel = syn[(syn["data_evento"] == day) & (syn["carburante"] == fuel)]
    passed = dict(zip(sel["metodo"], sel["supera_controllo"]))
    name_of = {"grezzo": "raw", "corretto": "cost-adjusted",
               "did": "difference-in-differences"}

    th.section("Share of the tax change visible at the pump",
               "Same stations before and after; 1 = the whole change passed on. Shaded "
               "bands: 95% bootstrap intervals. Dotted lines fail the pre-trend check.")
    fig = go.Figure()
    for key in ["grezzo", "corretto", "did"]:
        col = f"passthrough_{key}"
        if col not in e or e[col].isna().all():
            continue
        color = th.COLOR[key]
        if f"{col}_lo" in e and e[f"{col}_lo"].notna().any():
            fig.add_scatter(x=e["k"], y=e[f"{col}_hi"], line=dict(width=0),
                            showlegend=False, hoverinfo="skip")
            fig.add_scatter(x=e["k"], y=e[f"{col}_lo"], line=dict(width=0),
                            fill="tonexty", fillcolor=th.rgba(color, 0.12),
                            showlegend=False, hoverinfo="skip")
        good = passed.get(name_of[key], True)
        fig.add_scatter(x=e["k"], y=e[col],
                        name=METHOD_LABEL[key] + ("" if good else " (read with caution)"),
                        line=dict(color=color, dash="solid" if good else "dot"),
                        hovertemplate="%{y:.0%}")
    th.ref_line(fig, y=1, label="full pass-through")
    th.ref_line(fig, x=0, label="change")
    fig.update_layout(height=430, hovermode="x unified",
                      xaxis_title="days from the change",
                      yaxis=dict(title="share passed on", tickformat=".0%"))
    th.chart(fig, fmt=".2%", x_label="Day from the change:")

    pr = pre[(pre["data_evento"] == day) & (pre["carburante"] == fuel)]
    if len(pr):
        pr = pr.iloc[0]
        txt = (f"Before the change (days −7 to −2) the price was on average "
               f"{pr['pre_grezzo_cent']:+.1f} cents away from day −1 "
               f"({pr['pre_grezzo']:+.0%} of the tax change).")
        failed = [m for m, good in passed.items() if not good]
        if failed:
            st.warning(txt + " Pre-trend check failed for: " + ", ".join(failed)
                       + ". Those lines (dotted) are to be read with caution.", icon="⚠️")
        else:
            st.success(txt + " Pre-trend check passed for every method shown.", icon="✅")
    nxt = ev_f.loc[ev_f["data"] == day, "giorni_al_prossimo"].iloc[0]
    if pd.notna(nxt) and nxt <= 14:
        st.warning(f"The next excise change for this fuel came {int(nxt)} days later: "
                   "after that day the curve mixes two changes.", icon="⚠️")
    with st.expander("How the three methods work"):
        st.markdown(
            "- **Raw:** price change / tax change. It also contains oil price movements "
            "in the same days.\n"
            "- **Cost-adjusted:** subtracts the change that the rockets-and-feathers model "
            "predicts from the actual Brent path.\n"
            "- **Difference-in-differences:** removes what moved both fuels, when only "
            "one fuel's tax changed (or the two moved in opposite directions).\n\n"
            "Horizons of 1–7 days are the most reliable: later, other news piles up. The "
            "bootstrap intervals only measure differences between stations, not shocks "
            "common to all of them, so the true uncertainty is larger.")

    excise_cols = {
        "data_evento": date_col(), "delta_tassa": num("Tax change (€/l)", "%+.3f"),
        "metodo": "Method", "k1": pct("After 1 day"), "k7": pct("After 7 days"),
        "k7_lo": pct("7d · 95% low"), "k7_hi": pct("7d · 95% high"),
        "pre_cent": num("Move before (cents)", "%+.1f",
                        help="Price movement on days −7..−2 vs day −1"),
        "orizzonte_max": num("Days of data", "%d")}
    sf = syn[syn["carburante"] == fuel].assign(metodo=lambda d: d["metodo"].map(
        {"raw": "Raw", "cost-adjusted": "Cost-adjusted",
         "difference-in-differences": "DiD"}))
    th.section("Main results", "Changes that pass the pre-trend check: prices were not "
                               "already moving in the week before.")
    table(sf[sf["supera_controllo"]], excise_cols)
    if fuel == "gasolio":
        th.note("<b>Diesel-only changes:</b> none passes the check with all three methods "
                "over 7 days. 23 May 2026 passes with raw and cost-adjusted, 7 June and "
                "28 July 2026 only with difference-in-differences, 26 September 2026 with "
                "all three but only 4 days of data.")
    th.section("Read with caution", "Pre-trend check failed: the before/after comparison "
                                    "mixes an earlier movement with the effect of the tax.")
    table(sf[~sf["supera_controllo"]], excise_cols)
    with st.expander("Pre-trend check, detail"):
        table(pre[pre["carburante"] == fuel], {
            "data_evento": date_col(), "delta_tassa": num("Tax change (€/l)", "%+.3f"),
            "pre_grezzo": pct("Prices: move before"),
            "pre_grezzo_cent": num("Prices: cents", "%+.1f"),
            "pre_grezzo_allarme": st.column_config.CheckboxColumn("Prices: flagged"),
            "pre_did": pct("DiD: move before"),
            "pre_did_cent": num("DiD: cents", "%+.1f"),
            "pre_did_allarme": st.column_config.CheckboxColumn("DiD: flagged")})
        st.caption("Price on days −7..−2 minus price on day −1, as a share of the tax "
                   "change and in cents. Flagged = more than 10% of the tax change.")

    br = load_csv("accise/passthrough_marchi.csv", ("data_evento",))
    b = br[(br["data_evento"] == day) & (br["carburante"] == fuel) & (br["k"] == 7)]
    if len(b):
        th.section("By brand, 7 days after this change", "Raw pass-through.")
        b = b.sort_values("passthrough_grezzo")
        fig = go.Figure(go.Bar(
            x=b["passthrough_grezzo"], y=b["gruppo"], orientation="h",
            marker=dict(color=th.COLOR["grezzo"], line=dict(width=0)),
            text=[f"{v:.0%}" for v in b["passthrough_grezzo"]], textposition="outside",
            textfont=dict(color=th.INK_2, size=12), cliponaxis=False,
            hovertemplate="<b>%{y}</b>: %{x:.2%}<extra></extra>"))
        fig.update_layout(height=34 * len(b) + 60, bargap=0.38, showlegend=False,
                          xaxis=dict(tickformat=".0%", showgrid=True, gridcolor=th.GRID,
                                     title=None),
                          yaxis=dict(showgrid=False, title=None),
                          margin=dict(l=8, r=40, t=10, b=8))
        th.chart(fig)

# ---------------------------------------------------------------- Price sign
with tabs[3]:
    d = load_csv("cartello/dispersione_nazionale.csv", ("data",))
    d = d[d["carburante"] == fuel]
    measures = {"sd_cent": "Std. deviation (cents)", "cv": "Coefficient of variation",
                "p90_p10_cent": "90th − 10th percentile (cents)"}
    metric = st.pills("Measure", list(measures), format_func=measures.get,
                                  default="sd_cent", key="measure") or "sd_cent"
    th.section("Price dispersion inside provinces",
               "Self service, off motorway, averaged over provinces. From 1 August 2023 "
               "stations must display the regional average price next to their own.")
    fig = go.Figure(go.Scatter(x=d["data"], y=d[metric], name=measures[metric],
                               line=dict(color=th.BLUE),
                               hovertemplate="%{x|%-d %b %Y}: %{y:.3f}<extra></extra>"))
    ref = pd.Timestamp("2023-08-01")
    fig.add_vrect(x0=ref - pd.DateOffset(months=6), x1=ref + pd.DateOffset(months=6),
                  fillcolor=th.rgba(th.FUEL_B, 0.06), line_width=0)
    th.ref_line(fig, x=ref.timestamp() * 1000, label="sign mandatory")
    fig.update_layout(height=420, showlegend=False, yaxis_title=measures[metric])
    if metric == "cv":
        fig.update_yaxes(tickformat=".1%")
    th.chart(fig, unit="" if metric == "cv" else "cents",
             fmt=".2%" if metric == "cv" else ".2f")
    st.caption("Shaded: the ±6 months window used in the before/after comparison.")
    m = load_csv("cartello/modelli.csv")
    m = m.assign(
        modello=m["modello"].map({"serie storica nazionale": "National time series",
                                  "panel province (effetti fissi)": "Province panel (fixed effects)"}),
        finestra=m["finestra"].str.replace(" mesi", " months").radd("±"),
        variabile=m["variabile"].map(measures).fillna(m["variabile"]))
    table(m[m["carburante"] == fuel], {
        "modello": "Model", "finestra": "Window", "variabile": "Measure",
        "coef_post": num("Jump after the sign", "%+.3f"),
        "se_post": num("Std. error", "%.3f"), "p_post": num("p-value", "%.3f"),
        "media_prima": num("Mean before", "%.3f"), "media_dopo": num("Mean after", "%.3f"),
        "n": num("Observations", "%d")})
    st.caption("Jump in dispersion on 1 August 2023, controlling for a trend, Brent level "
               "and Brent volatility. Other things changed in the same months (cost "
               "volatility, summer demand, compliance checks): the jump cannot be "
               "attributed to the sign alone.")

# ---------------------------------------------------------------- Data quality
with tabs[4]:
    th.section("Check 1 · Our regional averages vs MIMIT, same day",
               "Self service, off motorway. Target: within 1 cent.")
    reg = load_csv("qa/sprint2_regioni_oggi.csv")
    reg = reg[reg["carburante_raw"].str.lower() == fuel]
    table(reg.assign(diff_cent=reg["differenza"] * 100), {
        "area_mimit": "Region", "media_mimit": num("MIMIT average (€/l)", "%.3f"),
        "nostra_media": num("FuelPass average (€/l)", "%.3f"),
        "diff_cent": num("Difference (cents)", "%.2f"),
        "entro_1_cent": st.column_config.CheckboxColumn("Within 1 cent")})
    st.caption(f"MIMIT snapshot of {reg['snapshot'].iloc[0]}.")

    def two_lines(df, ours, official, official_name, title, sub):
        th.section(title, sub)
        fig = go.Figure()
        fig.add_scatter(x=df["data"], y=df[ours], name="FuelPass (our data)",
                        line=dict(color=th.COLOR["ours"]), hovertemplate="%{y:.3f} €/l")
        fig.add_scatter(x=df["data"], y=df[official], name=official_name,
                        line=dict(color=th.COLOR["official"]),
                        hovertemplate="%{y:.3f} €/l")
        fig.update_layout(height=360, hovermode="x unified",
                          yaxis=dict(title="euro per litre", tickformat=".2f"))
        th.chart(fig, unit="€/l")

    w = load_csv("qa/sprint2_settimanale.csv", ("data",))
    two_lines(w[w["carburante"] == fuel], "media_recenti", "wob_con_tasse",
              "EU Weekly Oil Bulletin", "Check 2 · National average vs EU Weekly Oil Bulletin",
              "Pump price with taxes, mean of the 7 days ending on each Monday.")
    n = load_csv("qa/sprint3_netto_settimanale.csv", ("data",))
    two_lines(n[n["carburante"] == fuel], "netto_nostro", "wob_senza_tasse",
              "EU Weekly Oil Bulletin (without taxes)",
              "Check 3 · Our net price vs weekly industrial price",
              "Price without excise and VAT.")
    th.section("Rows removed while cleaning", "Price files, one row per quarter.")
    log = load_csv("qa/clean_log.csv")
    table(log[log["dataset"] == "prezzi"], {
        "quarter": "Quarter", "files": num("Daily files", "%d"),
        "rows_raw": num("Rows read", "%d"),
        "rows_benzina_gasolio": num("Petrol & diesel rows", "%d"),
        "rows_out_of_range": num("Outside 1–3 €/l", "%d"),
        "rows_unparsable": num("Unreadable dates", "%d"),
        "rows_duplicates": num("Duplicates", "%d"),
        "rows_final": num("Rows kept", "%d")})

# ---------------------------------------------------------------- Method
with tabs[5]:
    st.markdown((ROOT / "docs" / "metodo.md").read_text(encoding="utf-8"))

# ---------------------------------------------------------------- footer
th.footer(
    author="Othman Niass", linkedin=LINKEDIN, github=GITHUB,
    sources="MIMIT fuel price open data (daily prices at 8:00 and station registry) · "
            "Brent crude and EIA New York Harbor spot prices (FRED) · EUR/USD reference "
            "rate (European Central Bank) · excise duties from the legal acts · EU Weekly "
            "Oil Bulletin for validation.",
    updated=f"Data through 30 September 2026 · last update {LAST_UPDATE}",
    caveat="The data show patterns, not their cause.")
