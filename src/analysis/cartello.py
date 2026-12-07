"""Did price dispersion change after the average-price sign became mandatory?

From 1 August 2023 every station must display the regional (motorway: national)
average price next to its own (DL 5/2023). One hypothesis is that the sign makes
prices converge towards the average (less dispersion); another is that it helps
stations coordinate. The data can only show whether dispersion changed around
that date, not why.

Dispersion, for each province, fuel and day (self service, prices communicated
in the last 8 days, stations off the motorway):
  sd_cent  standard deviation of the pump price, euro cents
  cv       coefficient of variation = sd / mean

Models (window: 6 months before and after; robustness: 12 months):
  1. interrupted time series on the national daily average of province sd:
       sd_t = a + b*post_t + c*trend_t + d*post_t*trend_t
              + e*brent_t + f*|7-day change in brent|_t + weekday + u_t
     with Newey-West standard errors (b = jump on 1 August 2023).
  2. panel of provinces (linearmodels PanelOLS) with province fixed effects,
     same regressors, standard errors clustered by province.

Outputs: outputs/cartello/dispersione_nazionale.csv (daily mean of province
dispersion), outputs/cartello/modelli.csv, data/clean/dispersione_province.parquet
Usage: python src/analysis/cartello.py
"""

import sys
from pathlib import Path

import pandas as pd
import statsmodels.formula.api as smf
from linearmodels.panel import PanelOLS

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis.common import CLEAN, connect, out_dir  # noqa: E402

EVENT = pd.Timestamp("2023-08-01")
WINDOWS = {"6 mesi": 182, "12 mesi": 365}
MIN_STATIONS = 10


def province_dispersion(con) -> pd.DataFrame:
    return con.execute(f"""
        SELECT data, carburante, sigla, regione,
               stddev_samp(prezzo) * 100 AS sd_cent,
               stddev_samp(prezzo) / avg(prezzo) AS cv,
               (quantile_cont(prezzo, 0.9) - quantile_cont(prezzo, 0.1)) * 100 AS p90_p10_cent,
               avg(prezzo) AS media, count(*) AS n,
               any_value(brent_eur_l) AS brent
        FROM pn
        WHERE is_self = 1 AND recente = 1 AND autostrada = 0 AND sigla IS NOT NULL
        GROUP BY ALL
        HAVING count(*) >= {MIN_STATIONS}
        ORDER BY data, carburante, sigla
    """).df()


def add_regressors(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["post"] = (df["data"] >= EVENT).astype(int)
    df["trend"] = (df["data"] - EVENT).dt.days / 30.4  # months from the event
    df["post_trend"] = df["post"] * df["trend"]
    df["giorno_sett"] = df["data"].dt.day_of_week.astype(str)
    return df


def its_national(disp: pd.DataFrame, fuel: str, days: int) -> dict:
    nat = (disp[disp["carburante"] == fuel]
           .groupby("data").agg(sd_cent=("sd_cent", "mean"), cv=("cv", "mean"),
                                brent=("brent", "first"))
           .asfreq("D"))
    nat["vol_brent"] = nat["brent"].diff(7).abs() * 100  # cents
    nat = add_regressors(nat.reset_index())
    w = nat[(nat["data"] - EVENT).dt.days.abs() <= days].dropna()
    res = {}
    for y in ["sd_cent", "cv"]:
        f = smf.ols(f"{y} ~ post + trend + post_trend + brent + vol_brent + C(giorno_sett)",
                    data=w).fit(cov_type="HAC", cov_kwds={"maxlags": 14})
        res[y] = {"coef_post": f.params["post"], "se_post": f.bse["post"],
                  "p_post": f.pvalues["post"],
                  "coef_post_trend": f.params["post_trend"],
                  "p_post_trend": f.pvalues["post_trend"],
                  "media_prima": w.loc[w["post"] == 0, y].mean(),
                  "media_dopo": w.loc[w["post"] == 1, y].mean(), "n": int(f.nobs)}
    return res


def panel_provinces(disp: pd.DataFrame, fuel: str, days: int) -> dict:
    d = disp[(disp["carburante"] == fuel)
             & ((disp["data"] - EVENT).dt.days.abs() <= days)].copy()
    d = d.sort_values(["sigla", "data"])
    d["vol_brent"] = d.groupby("sigla")["brent"].diff(7).abs() * 100
    d = add_regressors(d).dropna(subset=["vol_brent"])
    d = d.set_index(["sigla", "data"])
    exog = d[["post", "trend", "post_trend", "brent", "vol_brent"]]
    f = PanelOLS(d["sd_cent"], exog, entity_effects=True).fit(
        cov_type="clustered", cluster_entity=True)
    return {"coef_post": f.params["post"], "se_post": f.std_errors["post"],
            "p_post": f.pvalues["post"], "coef_post_trend": f.params["post_trend"],
            "p_post_trend": f.pvalues["post_trend"], "n": int(f.nobs),
            "media_prima": d.loc[d["post"] == 0, "sd_cent"].mean(),
            "media_dopo": d.loc[d["post"] == 1, "sd_cent"].mean()}


def main() -> None:
    con = connect()
    out = out_dir("cartello")
    disp = province_dispersion(con)
    # Province-level file is large: it stays in data/clean (not on GitHub)
    disp.to_parquet(CLEAN / "dispersione_province.parquet", index=False)
    (disp.groupby(["data", "carburante"])[["sd_cent", "cv", "p90_p10_cent"]].mean()
     .reset_index().to_csv(out / "dispersione_nazionale.csv", index=False))
    rows = []
    for fuel in ["benzina", "gasolio"]:
        for wname, days in WINDOWS.items():
            for y, r in its_national(disp, fuel, days).items():
                rows.append({"modello": "serie storica nazionale", "carburante": fuel,
                             "finestra": wname, "variabile": y, **r})
            rows.append({"modello": "panel province (effetti fissi)", "carburante": fuel,
                         "finestra": wname, "variabile": "sd_cent",
                         **panel_provinces(disp, fuel, days)})
    res = pd.DataFrame(rows)
    res.to_csv(out / "modelli.csv", index=False)
    print(res.round(4).to_string(index=False))
    print(f"Saved results in {out}")


if __name__ == "__main__":
    main()
