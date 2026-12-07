"""How much of each excise change reached the pump?

Events: every change of the excise rate in data/reference/accise.csv between
January 2022 and September 2026 (the 2022 cuts, their end, the 2025-2026
realignment and the 2026 emergency cuts and extensions).

For each event day e and each horizon k (-7..+14 days) we take the stations with
a self-service price both on day e-1 and on day e+k (same stations, so entries and
exits do not move the average) and compute the mean price change.

  tax change (euro/litre, VAT included) = (new rate - old rate) * 1.22
  raw pass-through(k) = mean price change(k) / tax change
  DiD pass-through(k) = (change treated fuel - change other fuel) /
                        (tax change treated fuel - tax change other fuel)

DiD is computed only when the two fuels had different tax changes: the other
fuel then absorbs what moves both prices (crude oil, exchange rate, demand).

Cost-adjusted pass-through (all events): the national error correction model of
rockets_feathers.py (self service, net price) forecasts, from the actual history
up to day e-1 and the actual Brent of the following days, how the net price would
have moved without the tax change. Then
  adjusted pass-through(k) = (mean price change(k) - 1.22 * forecast net change(k))
                             / tax change
1.0 = full pass-through; 0.5 = half of the tax change reached the pump.

Outputs (outputs/accise/): eventi.csv, passthrough.csv, passthrough_marchi.csv
Usage: python src/analysis/accise_passthrough.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis.common import ROOT, VAT, connect, out_dir  # noqa: E402
from analysis.rockets_feathers import K, L, build_design, group_series  # noqa: E402

PRE, POST = 7, 14


def find_events() -> pd.DataFrame:
    acc = pd.read_csv(ROOT / "data" / "reference" / "accise.csv",
                      parse_dates=["data_inizio", "data_fine"])
    rows = []
    for fuel, a in acc.sort_values("data_inizio").groupby("carburante"):
        a = a.reset_index(drop=True)
        for i in range(1, len(a)):
            rows.append({"data": a.loc[i, "data_inizio"], "carburante": fuel,
                         "aliquota_prima": a.loc[i - 1, "aliquota_eur_1000l"],
                         "aliquota_dopo": a.loc[i, "aliquota_eur_1000l"]})
    ev = pd.DataFrame(rows)
    ev["delta_tassa"] = (ev["aliquota_dopo"] - ev["aliquota_prima"]) / 1000 * VAT
    # Days until the next change of the same fuel (windows may overlap)
    ev = ev.sort_values(["carburante", "data"])
    ev["giorni_al_prossimo"] = (ev.groupby("carburante")["data"].shift(-1)
                                - ev["data"]).dt.days
    return ev.sort_values(["data", "carburante"]).reset_index(drop=True)


def price_changes(con, day: pd.Timestamp, by: str) -> pd.DataFrame:
    """Mean price change from day-1 to day+k, same stations, by fuel (and group)."""
    d0 = (day - pd.Timedelta(days=1)).date()
    lo = (day - pd.Timedelta(days=PRE)).date()
    hi = (day + pd.Timedelta(days=POST)).date()
    return con.execute(f"""
        WITH base AS (
            SELECT id_impianto, carburante, prezzo AS p0, brent_eur_l AS c0, {by} AS gruppo
            FROM pn WHERE is_self = 1 AND data = DATE '{d0}'
        ),
        win AS (
            SELECT id_impianto, carburante, data, prezzo AS p1, brent_eur_l AS c1
            FROM pn WHERE is_self = 1 AND data BETWEEN DATE '{lo}' AND DATE '{hi}'
        )
        SELECT b.gruppo, b.carburante,
               date_diff('day', DATE '{day.date()}', CAST(w.data AS DATE)) AS k,
               avg(w.p1 - b.p0) AS delta_prezzo,
               avg(w.c1 - b.c0) AS delta_brent_eur_l,
               count(*) AS n_distributori
        FROM base b JOIN win w USING (id_impianto, carburante)
        GROUP BY ALL
    """).df()


def national_models(con) -> dict:
    """National ECM per fuel: fitted coefficients plus the daily series."""
    series = group_series(con, "'Italia'", "is_self = 1")
    # Brent from the complete daily cost table: it has no gaps, unlike prices
    brent = con.execute("SELECT data, brent_eur_l AS c FROM costi").df().set_index("data")
    models = {}
    for fuel, s in series.groupby("carburante"):
        s = s[["data", "p", "c"]]
        X, y, lr = build_design(s)
        fit = sm.OLS(y, X).fit()
        daily = s.set_index("data").asfreq("D")
        daily["c"] = brent["c"].reindex(daily.index)
        models[fuel] = (fit.params, lr, daily)
    return models


def forecast_net_change(model, day: pd.Timestamp) -> pd.Series:
    """Forecast change of the national net price from day-1 to day+k (k=0..POST),
    using actual Brent and the model, without the tax change."""
    params, lr, s = model
    p = s["p"].copy()
    c = s["c"]
    start = day - pd.Timedelta(days=1)
    if pd.isna(p.get(start)):
        return pd.Series(dtype=float)
    dates = pd.date_range(day, day + pd.Timedelta(days=POST))
    dates = dates[dates <= c.index.max()]
    p_hat = p.copy()
    p_hat[p_hat.index >= day] = np.nan
    # Days missing before the event (gaps in the archive) are filled in a straight line
    p_hat = p_hat.interpolate(limit_area="inside")
    for t in dates:
        v = params["const"]
        for i in range(K + 1):
            dc = c[t - pd.Timedelta(days=i)] - c[t - pd.Timedelta(days=i + 1)]
            v += params[f"dcp{i}"] * max(dc, 0) + params[f"dcm{i}"] * min(dc, 0)
        for j in range(1, L + 1):
            a, b = t - pd.Timedelta(days=j), t - pd.Timedelta(days=j + 1)
            dp = p_hat[a] - p_hat[b]
            v += params[f"dpp{j}"] * max(dp, 0) + params[f"dpm{j}"] * min(dp, 0)
        prev = t - pd.Timedelta(days=1)
        v += params["z1"] * (p_hat[prev] - lr["alpha"] - lr["phi"] * c[prev])
        p_hat[t] = p_hat[prev] + v
    out = p_hat[dates] - p_hat[start]
    out.index = (out.index - day).days
    return out


def passthrough(ev: pd.DataFrame, ch: pd.DataFrame) -> pd.DataFrame:
    out = []
    for day, evs in ev.groupby("data"):
        taxes = dict(zip(evs["carburante"], evs["delta_tassa"]))
        c = ch[ch["data_evento"] == day]
        wide = c.pivot_table(index=["gruppo", "k"], columns="carburante",
                             values="delta_prezzo")
        for fuel in ["benzina", "gasolio"]:
            other = "gasolio" if fuel == "benzina" else "benzina"
            t, t_other = taxes.get(fuel, 0.0), taxes.get(other, 0.0)
            if t == 0 or fuel not in wide:
                continue
            r = wide.reset_index()[["gruppo", "k"]].copy()
            r["data_evento"], r["carburante"], r["delta_tassa"] = day, fuel, t
            r["delta_prezzo"] = wide[fuel].to_numpy()
            r["passthrough_grezzo"] = r["delta_prezzo"] / t
            if t != t_other and other in wide:
                r["delta_prezzo_controllo"] = wide[other].to_numpy()
                r["passthrough_did"] = ((r["delta_prezzo"] - r["delta_prezzo_controllo"])
                                        / (t - t_other))
            extra = c[c["carburante"] == fuel][["gruppo", "k", "delta_brent_eur_l",
                                                "n_distributori"]]
            out.append(r.merge(extra, on=["gruppo", "k"], how="left"))
    return pd.concat(out, ignore_index=True)


def main() -> None:
    con = connect()
    out = out_dir("accise")
    ev = find_events()
    ev.to_csv(out / "eventi.csv", index=False)
    print(ev.to_string(index=False))

    models = national_models(con)
    fc = []
    for r in ev.itertuples():
        f = forecast_net_change(models[r.carburante], r.data)
        fc.append(pd.DataFrame({"data_evento": r.data, "carburante": r.carburante,
                                "k": f.index, "delta_netto_previsto": f.values}))
    fc = pd.concat(fc, ignore_index=True)

    for by, name in [("'Italia'", "passthrough.csv"), ("marchio", "passthrough_marchi.csv")]:
        frames = []
        for day in ev["data"].drop_duplicates():
            frames.append(price_changes(con, day, by).assign(data_evento=day))
        ch = pd.concat(frames, ignore_index=True)
        pt = passthrough(ev, ch).merge(fc, on=["data_evento", "carburante", "k"],
                                       how="left")
        pt["passthrough_corretto"] = ((pt["delta_prezzo"] - VAT * pt["delta_netto_previsto"])
                                      / pt["delta_tassa"])
        pt = pt.merge(
            ev[["data", "carburante", "giorni_al_prossimo"]].rename(
                columns={"data": "data_evento"}),
            on=["data_evento", "carburante"], how="left")
        pt.sort_values(["data_evento", "carburante", "gruppo", "k"]).to_csv(
            out / name, index=False)
        if by == "'Italia'":
            show = pt[pt["k"].isin([0, 1, 7, 14])].pivot_table(
                index=["data_evento", "carburante", "delta_tassa"], columns="k",
                values=["passthrough_grezzo", "passthrough_corretto", "passthrough_did"])
            print(show.round(2).to_string())
    print(f"Saved results in {out}")


if __name__ == "__main__":
    main()
