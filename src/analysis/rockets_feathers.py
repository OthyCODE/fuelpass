"""Rockets and feathers: do pump prices follow cost increases faster than decreases?

Model: asymmetric error correction model (Borenstein, Cameron and Gilbert 1997),
estimated on daily data for each group (national, brand, motorway, province):

  dp_t = a + sum_{i=0..K} (b+_i dc+_{t-i} + b-_i dc-_{t-i})
           + sum_{j=1..L} (g+_j dp+_{t-j} + g-_j dp-_{t-j})
           + theta * z_{t-1} + e_t

  p  = group average NET price (price / 1.22 - excise), euro/litre
  c  = Brent in euro/litre
  dc+ = max(dc, 0), dc- = min(dc, 0) (same for dp)
  z  = p - alpha - phi * c, residual of the long-run relation (OLS in levels)

From the estimates we simulate the cumulative response of p to a permanent
+1 cent and -1 cent change in c (cumulative response functions, CRF).
Asymmetry at day k = response to the increase - response to the decrease
(both as positive numbers). Confidence intervals: 500 draws of the coefficients
from a normal distribution with Newey-West (HAC) covariance.

Sample: self-service prices communicated in the last 8 days (MIMIT rule).
Served prices are estimated only at national level. Robustness:
  - national and brand models re-estimated on 2023-2025 only (no 2022 crisis,
    no 2026 cuts);
  - national model with a different cost: the EIA New York Harbor spot price of
    the same refined product (gasoline, ultra-low-sulfur diesel) instead of Brent,
    on the whole period, 2022, 2023-2025 and 2026 (robustezza_costo.csv).

Outputs (outputs/rockets_feathers/):
  serie_nazionali.parquet  daily national series used by the app
  crf.csv                  responses day by day for every group
  sintesi.csv              one row per group: key numbers
  province_centroidi.csv   mean coordinates of the stations of each province
  robustezza_costo.csv     national results by cost measure and period
  crf_robustezza_costo.csv responses day by day for the same models

Usage: python src/analysis/rockets_feathers.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis.common import connect, out_dir  # noqa: E402

K = 14          # days of cost lags
L = 7           # days of own-price lags
HORIZON = 30    # days simulated
N_DRAWS = 500
HAC_LAGS = 7
MIN_STATIONS = 5  # a group-day needs at least this many prices
RNG = np.random.default_rng(42)


# Cost measures: Brent (main) and the EIA New York Harbor spot price of the same
# refined product (robustness: includes the refining margin)
COSTS = {"brent": "brent_eur_l", "prodotto": "prodotto_eur_l"}
PERIODS = {
    "2022-2026": ("2022-01-01", "2026-09-30"),
    "2022": ("2022-01-01", "2022-12-31"),
    "2023-2025": ("2023-01-01", "2025-12-31"),
    "2026": ("2026-01-01", "2026-09-30"),
}


def group_series(con, group_sql: str, where: str = "is_self = 1",
                 cost_col: str = "brent_eur_l") -> pd.DataFrame:
    """Daily average net price by group and fuel, plus cost."""
    return con.execute(f"""
        SELECT {group_sql} AS gruppo, carburante, data,
               avg(netto) AS p, avg(prezzo) AS prezzo, any_value({cost_col}) AS c,
               count(*) AS n
        FROM pn
        WHERE recente = 1 AND {where}
        GROUP BY ALL
        HAVING count(*) >= {MIN_STATIONS}
        ORDER BY 1, 2, 3
    """).df()


def build_design(s: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series, dict]:
    """Regressors of the ECM for one daily series (index = calendar days)."""
    s = s.set_index("data").asfreq("D")  # missing days become NaN
    lr = sm.OLS(s["p"], sm.add_constant(s["c"]), missing="drop").fit()
    alpha, phi = lr.params["const"], lr.params["c"]
    z = s["p"] - alpha - phi * s["c"]
    dp, dc = s["p"].diff(), s["c"].diff()
    X = pd.DataFrame(index=s.index)
    for i in range(K + 1):
        X[f"dcp{i}"] = dc.clip(lower=0).shift(i)
        X[f"dcm{i}"] = dc.clip(upper=0).shift(i)
    for j in range(1, L + 1):
        X[f"dpp{j}"] = dp.clip(lower=0).shift(j)
        X[f"dpm{j}"] = dp.clip(upper=0).shift(j)
    X["z1"] = z.shift(1)
    X = sm.add_constant(X)
    ok = X.notna().all(axis=1) & dp.notna()
    return X[ok], dp[ok], {"alpha": alpha, "phi": phi}


def simulate(params: pd.DataFrame, phi: float, shock: float) -> np.ndarray:
    """Cumulative change of p after a permanent change `shock` of c at day 0.

    params has one row per coefficient draw (columns = coefficient names), so
    all draws are simulated at once. Returns an array (draws, HORIZON + 1).
    """
    n, T = len(params), HORIZON + K + 1
    c = np.zeros(T)
    c[K:] = shock                      # cost jumps at index K (= day 0)
    dc = np.diff(c, prepend=0.0)
    P = {k: params[k].to_numpy() for k in params.columns}
    p = np.zeros((n, T))
    dp = np.zeros((n, T))
    for t in range(K, T):
        v = np.zeros(n)
        for i in range(K + 1):
            d = dc[t - i]
            v += P[f"dcp{i}"] * max(d, 0) + P[f"dcm{i}"] * min(d, 0)
        for j in range(1, L + 1):
            d = dp[:, t - j]
            v += P[f"dpp{j}"] * np.maximum(d, 0) + P[f"dpm{j}"] * np.minimum(d, 0)
        v += P["z1"] * (p[:, t - 1] - phi * c[t - 1])
        dp[:, t] = v
        p[:, t] = p[:, t - 1] + v
    return p[:, K:K + HORIZON + 1]     # day 0 .. HORIZON


def estimate(s: pd.DataFrame) -> tuple[pd.DataFrame, dict] | None:
    X, y, lr = build_design(s)
    if len(y) < 200:
        return None
    fit = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": HAC_LAGS})
    # The constant is a drift, not a response to costs: it is not simulated
    point = fit.params.to_frame().T
    up = simulate(point, lr["phi"], +0.01)[0] / 0.01
    down = -simulate(point, lr["phi"], -0.01)[0] / 0.01
    draws = pd.DataFrame(
        RNG.multivariate_normal(fit.params.values, fit.cov_params().values, N_DRAWS),
        columns=fit.params.index)
    asym = (simulate(draws, lr["phi"], +0.01) + simulate(draws, lr["phi"], -0.01)) / 0.01
    crf = pd.DataFrame({
        "giorno": np.arange(HORIZON + 1),
        "risposta_aumento": up,
        "risposta_calo": down,
        "asimmetria": up - down,
        "asimmetria_lo": np.percentile(asym, 2.5, axis=0),
        "asimmetria_hi": np.percentile(asym, 97.5, axis=0),
    })
    # Wald test: same cumulative short-run effect within 7 days?
    names = [f"dcp{i}" for i in range(8)] + [f"dcm{i}" for i in range(8)]
    r = np.zeros(len(fit.params))
    for n in names:
        r[fit.params.index.get_loc(n)] = 1 if n.startswith("dcp") else -1
    wald = fit.t_test(r)

    def half_life(curve: np.ndarray) -> float:
        target = 0.5 * curve[-1]
        hit = np.where(curve >= target)[0] if target > 0 else []
        return float(hit[0]) if len(hit) else np.nan

    info = {
        "n_giorni": int(fit.nobs),
        "phi_lungo_periodo": lr["phi"],
        "theta_correzione": fit.params["z1"],
        "risposta_aumento_7g": up[7], "risposta_calo_7g": down[7],
        "asimmetria_7g": up[7] - down[7],
        "asimmetria_7g_lo": crf.loc[7, "asimmetria_lo"],
        "asimmetria_7g_hi": crf.loc[7, "asimmetria_hi"],
        "asimmetria_14g": up[14] - down[14],
        "asimmetria_14g_lo": crf.loc[14, "asimmetria_lo"],
        "asimmetria_14g_hi": crf.loc[14, "asimmetria_hi"],
        "p_value_wald_7g": float(wald.pvalue),
        "mezza_vita_aumento": half_life(up), "mezza_vita_calo": half_life(down),
        "r2": fit.rsquared,
    }
    return crf, info


def run_groups(series: pd.DataFrame, tipo: str, modo: str) -> tuple[list, list]:
    crfs, infos = [], []
    for (g, fuel), s in series.groupby(["gruppo", "carburante"]):
        res = estimate(s[["data", "p", "c"]])
        if res is None:
            continue
        crf, info = res
        meta = {"tipo_gruppo": tipo, "gruppo": g, "carburante": fuel, "modalita": modo}
        crfs.append(crf.assign(**meta))
        infos.append({**meta, **info, "distributori_medi": s["n"].mean()})
        print(f"  {tipo:10s} {str(g)[:22]:22s} {fuel:8s} asym7 {info['asimmetria_7g']:+.3f} "
              f"[{info['asimmetria_7g_lo']:+.3f}, {info['asimmetria_7g_hi']:+.3f}]")
    return crfs, infos


def cost_robustness(con, out) -> None:
    """National self-service models with Brent vs refined-product cost, by period."""
    crfs, infos = [], []
    for cost_name, cost_col in COSTS.items():
        series = group_series(con, "'Italia'", "is_self = 1", cost_col)
        for period, (lo, hi) in PERIODS.items():
            sub = series[series["data"].between(lo, hi)]
            print(f"Cost {cost_name}, period {period}")
            c, i = run_groups(sub, "nazionale", "self")
            for x in c:
                x["costo"], x["periodo"] = cost_name, period
            for x in i:
                x["costo"], x["periodo"] = cost_name, period
            crfs += c
            infos += i
    pd.concat(crfs).to_csv(out / "crf_robustezza_costo.csv", index=False)
    pd.DataFrame(infos).to_csv(out / "robustezza_costo.csv", index=False)


def main() -> None:
    con = connect()
    out = out_dir("rockets_feathers")
    specs = [
        ("nazionale", "'Italia'", "is_self = 1", "self"),
        ("nazionale", "'Italia'", "is_self = 0", "servito"),
        ("marchio", "marchio", "is_self = 1", "self"),
        ("strada", "CASE WHEN autostrada = 1 THEN 'Autostrada' ELSE 'Altre strade' END",
         "is_self = 1", "self"),
        ("provincia", "sigla", "is_self = 1 AND sigla IS NOT NULL", "self"),
        # Robustness: without the 2022 energy crisis (wholesale diesel detached from
        # crude) and without the 2026 emergency excise changes
        ("nazionale 2023-2025", "'Italia'",
         "is_self = 1 AND data BETWEEN DATE '2023-01-01' AND DATE '2025-12-31'", "self"),
        ("marchio 2023-2025", "marchio",
         "is_self = 1 AND data BETWEEN DATE '2023-01-01' AND DATE '2025-12-31'", "self"),
    ]
    # Province centres (mean station coordinates) for the map in the app;
    # coordinates outside Italy's bounding box are data errors and are ignored
    con.execute("""
        SELECT sigla, provincia, regione, avg(latitudine) AS lat,
               avg(longitudine) AS lon, count(*) AS distributori
        FROM impianti
        WHERE sigla IS NOT NULL AND latitudine BETWEEN 35.4 AND 47.1
              AND longitudine BETWEEN 6.6 AND 18.6
        GROUP BY ALL
    """).df().to_csv(out / "province_centroidi.csv", index=False)
    crfs, infos = [], []
    for tipo, group_sql, where, modo in specs:
        print(f"Estimating {tipo} ({modo})")
        series = group_series(con, group_sql, where)
        if tipo == "nazionale":
            series.assign(modalita=modo).to_parquet(
                out / f"serie_nazionali_{modo}.parquet", index=False)
        c, i = run_groups(series, tipo, modo)
        crfs += c
        infos += i
    pd.concat(crfs).to_csv(out / "crf.csv", index=False)
    pd.DataFrame(infos).to_csv(out / "sintesi.csv", index=False)
    cost_robustness(con, out)
    print(f"Saved results in {out}")


if __name__ == "__main__":
    main()
