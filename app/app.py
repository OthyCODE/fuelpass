"""FuelPass – Streamlit app.

Reads only the small result files in outputs/, so it runs without the raw data.
Run from the project root:  streamlit run app/app.py
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
FUEL_LABEL = {"benzina": "Petrol", "gasolio": "Diesel"}

st.set_page_config(page_title="FuelPass", layout="wide")


@st.cache_data
def load_csv(rel: str, dates: tuple = ()) -> pd.DataFrame:
    return pd.read_csv(OUT / rel, parse_dates=list(dates), keep_default_na=False,
                       na_values=[""])


@st.cache_data
def load_parquet(rel: str) -> pd.DataFrame:
    return pd.read_parquet(OUT / rel)


def cents(x: float) -> str:
    return f"{x * 100:+.2f} c"


st.title("FuelPass")
st.markdown("by **Othman Niass** · [LinkedIn](https://www.linkedin.com/in/othman-niass) · "
            "[GitHub repository](https://github.com/OthyCODE/fuelpass)")
st.caption("How fast do Italian pump prices follow oil costs up and down? "
           "Daily prices of ~22,000 stations, January 2022 – September 2026 "
           "(MIMIT open data).")

fuel = st.sidebar.radio("Fuel", ["benzina", "gasolio"], format_func=FUEL_LABEL.get)
st.sidebar.markdown(
    "**Reading the results.** An asymmetry is not proof of collusion. It can also "
    "come from inventories bought at older prices, local competition, search costs "
    "of drivers or other costs not in the model. The data show patterns; they do not "
    "identify their cause.")

tabs = st.tabs(["Overview", "Rockets & feathers", "Excise cuts", "Price sign 2023",
                "Data quality", "Method & limits"])

# ---------------------------------------------------------------- Overview
def interval_text(lo: float, hi: float) -> str:
    """Plain-language reading of a 95% interval."""
    return ("clearly above zero" if lo > 0 else
            "clearly below zero" if hi < 0 else "not distinguishable from zero")


with tabs[0]:
    st.markdown(f"**Key results – {FUEL_LABEL[fuel].lower()}** "
                "(switch fuel in the sidebar)")
    k1, k2, k3 = st.columns(3)

    # 1. Rockets and feathers: national self-service asymmetry after 7 days
    rf = load_csv("rockets_feathers/sintesi.csv")
    nat = rf[(rf["gruppo"] == "Italia") & (rf["carburante"] == fuel)
             & (rf["modalita"] == "self")].set_index("tipo_gruppo")
    full, calm = nat.loc["nazionale"], nat.loc["nazionale 2023-2025"]
    with k1, st.container(border=True):
        st.metric("Rockets & feathers, 2022–2026",
                  f"{full['asimmetria_7g']:+.2f} c")
        st.caption(
            f"After 7 days, a 1-cent rise in crude oil has moved the price before taxes "
            f"{full['asimmetria_7g']:.2f} cents more than a 1-cent fall "
            f"({interval_text(full['asimmetria_7g_lo'], full['asimmetria_7g_hi'])}). "
            f"In the calmer 2023–2025 years: {calm['asimmetria_7g']:+.2f} c, "
            f"{interval_text(calm['asimmetria_7g_lo'], calm['asimmetria_7g_hi'])}.")

    # 2. Excise: largest change that passes the pre-trend check
    ex = load_csv("accise/sintesi.csv", ("data_evento",))
    ok = ex[(ex["carburante"] == fuel) & ex["supera_controllo"] & ex["k7"].notna()]
    top_day = ok.loc[ok["delta_tassa"].abs().idxmax(), "data_evento"]
    top = ok[ok["data_evento"] == top_day]
    lo7, hi7 = top["k7"].min(), top["k7"].max()
    with k2, st.container(border=True):
        st.metric("Excise changes", f"{lo7:.0%}–{hi7:.0%}" if hi7 - lo7 >= 0.005
                  else f"{lo7:.0%}")
        st.caption(
            f"of the {top['delta_tassa'].iloc[0] * 100:+.1f}-cent tax change of "
            f"{top_day:%-d %B %Y} reached the pump within 7 days: the largest change "
            "that passes the pre-trend check. The big cuts of 2022 and 2026 fail it "
            "and are shown with caution.")

    # 3. Average-price sign: change in price dispersion, two time windows
    cm = load_csv("cartello/modelli.csv")
    cm = cm[(cm["modello"] == "serie storica nazionale") & (cm["carburante"] == fuel)
            & (cm["variabile"] == "sd_cent")].set_index("finestra")["coef_post"]
    with k3, st.container(border=True):
        st.metric("Average-price sign, Aug 2023", "No robust effect")
        st.caption(
            f"Change in price dispersion inside provinces after the sign: "
            f"{cm['6 mesi']:+.2f} cents comparing ±6 months, {cm['12 mesi']:+.2f} cents "
            "comparing ±12 months. The result depends on the window chosen.")

    s = load_parquet("rockets_feathers/serie_nazionali_self.parquet")
    s = s[s["carburante"] == fuel]
    fig = go.Figure()
    # fixed colours, so that the reading guide below stays true with any theme
    fig.add_scatter(x=s["data"], y=s["prezzo"], name="Pump price (self)",
                    line=dict(color="#1f77b4"))
    fig.add_scatter(x=s["data"], y=s["p"], name="Net price (no excise, no VAT)",
                    line=dict(color="#ff7f0e"))
    fig.add_scatter(x=s["data"], y=s["c"], name="Brent crude, euro/litre",
                    line=dict(color="#2ca02c"))
    fig.update_layout(yaxis_title="euro per litre", hovermode="x unified",
                      legend=dict(orientation="h"), height=480)
    st.plotly_chart(fig, width="stretch")
    st.info("**What to look at:** the gap between the orange line (net price) and the green "
            "line (crude oil) is the margin for refining, transport and retail. It widened "
            "in 2022, especially for diesel, which is where most of the asymmetry comes "
            "from. The sudden drops of the blue line in March 2022 and March 2026 are the "
            "excise cuts.")
    st.markdown(
        "National daily average of self-service prices communicated in the last 8 days. "
        "Net price = price / 1.22 − excise duty of the day. "
        "The gap between net price and Brent is the margin for refining, logistics and "
        "retail.")

# ---------------------------------------------------------------- Rockets & feathers
with tabs[1]:
    crf = load_csv("rockets_feathers/crf.csv")
    syn = load_csv("rockets_feathers/sintesi.csv")
    period = st.radio("Period", ["full", "calm"], horizontal=True,
                      format_func={"full": "Jan 2022 – Sep 2026",
                                   "calm": "2023 – 2025 only (no 2022 crisis, no 2026 cuts)"}.get)
    suffix = "" if period == "full" else " 2023-2025"
    if period == "full":
        mode = st.radio("Service", ["self", "servito"], horizontal=True,
                        format_func={"self": "Self service", "servito": "Served"}.get)
    else:
        mode = "self"
    nat = crf[(crf["tipo_gruppo"] == "nazionale" + suffix) & (crf["carburante"] == fuel)
              & (crf["modalita"] == mode)]
    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure()
        fig.add_scatter(x=nat["giorno"], y=nat["risposta_aumento"],
                        name="after a 1 cent cost INCREASE")
        fig.add_scatter(x=nat["giorno"], y=nat["risposta_calo"],
                        name="after a 1 cent cost DECREASE")
        fig.update_layout(title="Cumulative response of the net price (cents)",
                          xaxis_title="days after the change", yaxis_title="cents",
                          legend=dict(orientation="h"), height=420)
        st.plotly_chart(fig, width="stretch")
    with c2:
        fig = go.Figure()
        fig.add_scatter(x=nat["giorno"], y=nat["asimmetria_hi"], line=dict(width=0),
                        showlegend=False)
        fig.add_scatter(x=nat["giorno"], y=nat["asimmetria_lo"], line=dict(width=0),
                        fill="tonexty", name="95% interval")
        fig.add_scatter(x=nat["giorno"], y=nat["asimmetria"], name="increase − decrease")
        fig.add_hline(y=0, line_dash="dot")
        fig.update_layout(title="Asymmetry (cents per 1 cent of cost)",
                          xaxis_title="days after the change", height=420,
                          legend=dict(orientation="h"))
        st.plotly_chart(fig, width="stretch")
    row = syn[(syn["tipo_gruppo"] == "nazionale" + suffix) & (syn["carburante"] == fuel)
              & (syn["modalita"] == mode)].iloc[0]
    st.markdown(
        f"After 7 days the net price has moved **{row.risposta_aumento_7g:.2f} cents** "
        f"for each cent of cost increase and **{row.risposta_calo_7g:.2f} cents** for each "
        f"cent of decrease. Difference: **{row.asimmetria_7g:+.2f}** "
        f"(95% interval {row.asimmetria_7g_lo:+.2f} to {row.asimmetria_7g_hi:+.2f}). "
        "A positive value means that the data show faster pass-through of increases.")
    st.info(
        "Over the whole period the data show a clear asymmetry for diesel at 7 days. "
        "On 2023–2025 alone it is small and not distinguishable from zero, for both "
        "fuels and every brand. The asymmetry therefore comes from the crisis years, "
        "when wholesale diesel prices moved very differently from crude oil. Brent "
        "does not capture refining margins, so this is one plausible explanation, not "
        "a proof of any conduct.")

    st.subheader("Robustness: cost = refined product instead of crude oil")
    rob = load_csv("rockets_feathers/robustezza_costo.csv")
    r = rob[rob["carburante"] == fuel].copy()
    r["costo"] = r["costo"].map({"brent": "Brent crude",
                                 "prodotto": "NY Harbor spot (gasoline / ULSD)"})
    fig = go.Figure()
    for cost, g in r.groupby("costo"):
        fig.add_scatter(x=g["periodo"], y=g["asimmetria_7g"], mode="markers", name=cost,
                        error_y=dict(type="data", symmetric=False,
                                     array=g["asimmetria_7g_hi"] - g["asimmetria_7g"],
                                     arrayminus=g["asimmetria_7g"] - g["asimmetria_7g_lo"]))
    fig.add_hline(y=0, line_dash="dot")
    fig.update_layout(yaxis_title="asymmetry at 7 days", height=380,
                      legend=dict(orientation="h"), scattermode="group")
    st.plotly_chart(fig, width="stretch")
    st.caption("Same national model (self service), with the cost measured by Brent or by "
               "the EIA New York Harbor spot price of the same refined product, which "
               "includes the refining margin. New York is not the Mediterranean market "
               "that supplies Italy (Platts prices are not free), so this is a proxy too.")
    st.dataframe(r[["costo", "periodo", "risposta_aumento_7g", "risposta_calo_7g",
                    "asimmetria_7g", "asimmetria_7g_lo", "asimmetria_7g_hi",
                    "asimmetria_14g", "phi_lungo_periodo", "theta_correzione"]].round(3),
                 hide_index=True)

    st.subheader("By group (self service, 7 days after the change)")
    kinds = ["marchio", "strada", "provincia"] if period == "full" else ["marchio"]
    kind = st.selectbox("Group", kinds,
                        format_func={"marchio": "Brand", "strada": "Road type",
                                     "provincia": "Province"}.get)
    g = syn[(syn["tipo_gruppo"] == kind + suffix) & (syn["carburante"] == fuel)].copy()
    if kind == "provincia":
        cen = load_csv("rockets_feathers/province_centroidi.csv")
        g = g.merge(cen, left_on="gruppo", right_on="sigla", how="left")
        fig = px.scatter_geo(g.dropna(subset=["lat"]), lat="lat", lon="lon",
                             color="asimmetria_7g", hover_name="provincia",
                             hover_data={"asimmetria_7g": ":.2f", "lat": False,
                                         "lon": False},
                             color_continuous_scale="RdBu_r",
                             color_continuous_midpoint=0, scope="europe", height=600)
        fig.update_geos(fitbounds="locations")
        fig.update_traces(marker=dict(size=11))
        st.plotly_chart(fig, width="stretch")
        st.caption("One dot per province (mean position of its stations), whole period. "
                   "Province estimates are noisy: look at the confidence intervals "
                   "in the table before comparing two provinces.")
    g = g.sort_values("asimmetria_7g")
    fig = go.Figure(go.Scatter(
        x=g["asimmetria_7g"], y=g["gruppo"].astype(str), mode="markers",
        error_x=dict(type="data", symmetric=False,
                     array=g["asimmetria_7g_hi"] - g["asimmetria_7g"],
                     arrayminus=g["asimmetria_7g"] - g["asimmetria_7g_lo"])))
    fig.add_vline(x=0, line_dash="dot")
    fig.update_layout(height=max(300, 18 * len(g)), xaxis_title="asymmetry at 7 days")
    st.plotly_chart(fig, width="stretch")
    st.dataframe(g[["gruppo", "risposta_aumento_7g", "risposta_calo_7g", "asimmetria_7g",
                    "asimmetria_7g_lo", "asimmetria_7g_hi", "p_value_wald_7g",
                    "distributori_medi"]].round(3), hide_index=True)

# ---------------------------------------------------------------- Excise cuts
with tabs[2]:
    ev = load_csv("accise/eventi.csv", ("data",))
    pt = load_csv("accise/passthrough.csv", ("data_evento",))
    ev_f = ev[ev["carburante"] == fuel]
    # options are plain date strings: widgets handle them more reliably than Timestamps
    labels = {str(d.date()): f"{d.date()}  ({cents(t)} tax incl. VAT)"
              for d, t in zip(ev_f["data"], ev_f["delta_tassa"])}
    day = pd.Timestamp(st.selectbox("Excise change", list(labels), format_func=labels.get,
                                    index=len(labels) - 1))
    e = pt[(pt["data_evento"] == day) & (pt["carburante"] == fuel)]
    syn = load_csv("accise/sintesi.csv", ("data_evento",))
    passed = dict(zip(syn.loc[(syn["data_evento"] == day) & (syn["carburante"] == fuel),
                              "metodo"],
                      syn.loc[(syn["data_evento"] == day) & (syn["carburante"] == fuel),
                              "supera_controllo"]))
    method_name = {"grezzo": "raw", "corretto": "cost-adjusted",
                   "did": "difference-in-differences"}
    fig = go.Figure()
    series = [("grezzo", "raw"),
              ("corretto", "cost-adjusted (model forecast with actual Brent)"),
              ("did", "difference-in-differences (other fuel as control)")]
    for key, label in series:
        col = f"passthrough_{key}"
        if col not in e or e[col].isna().all():
            continue
        if f"{col}_lo" in e and e[f"{col}_lo"].notna().any():
            fig.add_scatter(x=e["k"], y=e[f"{col}_hi"], line=dict(width=0),
                            showlegend=False, hoverinfo="skip")
            fig.add_scatter(x=e["k"], y=e[f"{col}_lo"], line=dict(width=0),
                            fill="tonexty", showlegend=False, hoverinfo="skip")
        ok = passed.get(method_name[key], True)
        fig.add_scatter(x=e["k"], y=e[col],
                        name=label + ("" if ok else " – read with caution"),
                        line=dict(dash="solid" if ok else "dot"))
    fig.add_hline(y=1, line_dash="dot", annotation_text="full pass-through")
    fig.add_vline(x=0, line_dash="dot")
    fig.update_layout(xaxis_title="days from the change", yaxis_title="share passed on",
                      legend=dict(orientation="h"), height=420)
    st.plotly_chart(fig, width="stretch")
    pre = load_csv("accise/pretrend.csv", ("data_evento",))
    pr = pre[(pre["data_evento"] == day) & (pre["carburante"] == fuel)]
    if len(pr):
        pr = pr.iloc[0]
        txt = (f"Before the change (days −7 to −2) the price was on average "
               f"{pr['pre_grezzo_cent']:+.1f} cents away from day −1 "
               f"({pr['pre_grezzo']:+.0%} of the tax change).")
        failed = [m for m, ok in passed.items() if not ok]
        if failed:
            st.warning(txt + " Pre-trend check failed for: " + ", ".join(failed)
                       + ". Those lines (dotted) are to be read with caution.")
        else:
            st.success(txt + " Pre-trend check passed for every method shown.")
    nxt = ev_f.loc[ev_f["data"] == day, "giorni_al_prossimo"].iloc[0]
    if pd.notna(nxt) and nxt <= 14:
        st.warning(f"The next excise change for this fuel came {int(nxt)} days later: "
                   "after that day the curve mixes two changes.")
    st.markdown(
        "Same stations before and after. Raw pass-through = price change / tax change. "
        "The raw number also contains oil price movements in the same days. The "
        "cost-adjusted version subtracts the change that the rockets-and-feathers model "
        "predicts from the actual Brent path. The difference-in-differences version "
        "removes what moved both fuels, when only one fuel's tax changed. "
        "Horizons of 1–7 days are the most reliable: later, other news piles up. "
        "Shaded bands: 95% bootstrap intervals (stations resampled). They only "
        "measure differences between stations, not shocks common to all of them, "
        "so the true uncertainty is larger.")
    cols = ["data_evento", "delta_tassa", "metodo", "k1", "k7", "k7_lo", "k7_hi",
            "pre_cent", "orizzonte_max", "giorni_al_prossimo"]
    sf = syn[syn["carburante"] == fuel].assign(data_evento=lambda d: d["data_evento"].dt.date)
    st.subheader("Main results: changes that pass the pre-trend check")
    st.dataframe(sf[sf["supera_controllo"]][cols].round(3), hide_index=True)
    if fuel == "gasolio":
        st.info("Diesel-only changes: none passes the check with all three methods "
                "over 7 days. 23 May 2026 passes with raw and cost-adjusted, 7 June and "
                "28 July 2026 only with difference-in-differences, 26 September 2026 "
                "with all three but only 4 days of data.")
    st.subheader("Read with caution: pre-trend check failed")
    st.dataframe(sf[~sf["supera_controllo"]][cols].round(3), hide_index=True)
    st.caption("k1 / k7 = share passed on after 1 / 7 days; k7_lo, k7_hi = 95% bootstrap "
               "interval; pre_cent = price movement before the change, in cents. "
               "orizzonte_max = last day with data.")
    st.subheader("Pre-trend check, detail")
    st.dataframe(pre[pre["carburante"] == fuel].assign(
        data_evento=lambda d: d["data_evento"].dt.date)[
        ["data_evento", "delta_tassa", "pre_grezzo", "pre_grezzo_cent", "pre_grezzo_allarme",
         "pre_did", "pre_did_cent", "pre_did_allarme"]].round(3), hide_index=True)
    st.caption("pre_* = price on days −7..−2 minus price on day −1, as a share of the tax "
               "change and in cents. Flag (allarme) = more than 10% of the tax change.")
    br = load_csv("accise/passthrough_marchi.csv", ("data_evento",))
    b = br[(br["data_evento"] == day) & (br["carburante"] == fuel) & (br["k"] == 7)]
    if len(b):
        st.subheader("By brand, 7 days after this change")
        st.plotly_chart(px.bar(b.sort_values("passthrough_grezzo"), x="passthrough_grezzo",
                               y="gruppo", orientation="h",
                               labels={"passthrough_grezzo": "raw pass-through",
                                       "gruppo": ""}),
                        width="stretch")

# ---------------------------------------------------------------- Price sign
with tabs[3]:
    d = load_csv("cartello/dispersione_nazionale.csv", ("data",))
    d = d[d["carburante"] == fuel]
    metric = st.radio("Measure", ["sd_cent", "cv", "p90_p10_cent"], horizontal=True,
                      format_func={"sd_cent": "Std. deviation (cents)",
                                   "cv": "Coefficient of variation",
                                   "p90_p10_cent": "90th − 10th percentile (cents)"}.get)
    fig = px.line(d, x="data", y=metric, labels={"data": "", metric: ""}, height=420)
    fig.add_vline(x=pd.Timestamp("2023-08-01").timestamp() * 1000, line_dash="dot",
                  annotation_text="average-price sign mandatory")
    st.plotly_chart(fig, width="stretch")
    st.markdown(
        "Price dispersion inside each province (self service, off motorway), averaged "
        "over provinces. From 1 August 2023 stations must display the regional average "
        "price next to their own.")
    m = load_csv("cartello/modelli.csv")
    st.dataframe(m[m["carburante"] == fuel].round(4), hide_index=True)
    st.caption("coef_post = jump in dispersion on 1 August 2023, controlling for a "
               "trend, Brent level and Brent volatility. Other things changed in the same "
               "months (cost volatility, demand in the summer, compliance checks): the "
               "jump cannot be attributed to the sign alone.")

# ---------------------------------------------------------------- Data quality
with tabs[4]:
    st.subheader("Rows removed while cleaning")
    st.dataframe(load_csv("qa/clean_log.csv"), hide_index=True)
    st.subheader("Check 1: our regional averages vs MIMIT, same day")
    st.dataframe(load_csv("qa/sprint2_regioni_oggi.csv").round(4), hide_index=True)
    st.subheader("Check 2: national average vs EU Weekly Oil Bulletin (Mondays)")
    w = load_csv("qa/sprint2_settimanale.csv", ("data",))
    w = w[w["carburante"] == fuel]
    st.plotly_chart(px.line(w, x="data", y=["media_recenti", "wob_con_tasse"],
                            labels={"value": "euro/litre", "data": ""}),
                    width="stretch")
    st.subheader("Check 3: our net price vs weekly industrial price")
    n = load_csv("qa/sprint3_netto_settimanale.csv", ("data",))
    n = n[n["carburante"] == fuel]
    st.plotly_chart(px.line(n, x="data", y=["netto_nostro", "wob_senza_tasse"],
                            labels={"value": "euro/litre", "data": ""}),
                    width="stretch")

# ---------------------------------------------------------------- Method
with tabs[5]:
    st.markdown((ROOT / "docs" / "metodo.md").read_text(encoding="utf-8"))
