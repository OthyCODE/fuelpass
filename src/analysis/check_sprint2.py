"""Sprint 2 check: do our average prices match the averages published by MIMIT?

MIMIT does not publish a history of its daily averages, so the check has two parts.

A. Same day, same definition. MIMIT publishes today's regional averages
   (MediaRegionaleStradale.csv). We download today's station prices and registry
   (src/download.py, data/raw/oggi/<date>/) and rebuild those averages with the
   MIMIT rule: arithmetic mean of self-service prices, stations off the motorway,
   prices communicated in the last 8 days. Pass if every region is within 1 cent.

B. Whole period. The EU Weekly Oil Bulletin reports, for each Monday, the Italian
   average consumer price sent by the Ministry. We compare it with our national
   self-service average. The Bulletin value matches best the mean of the 7 days
   ending on that Monday, so we compare with that mean (and, for reference, with
   the Monday alone). Pass if within 1 cent on the sample dates; we report the
   share of all Mondays within 1 cent.

Outputs: outputs/qa/sprint2_regioni_oggi.csv, outputs/qa/sprint2_settimanale.csv
Usage: python src/analysis/check_sprint2.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis.common import ROOT, connect, load_oil_bulletin, out_dir  # noqa: E402
from clean import read_daily  # noqa: E402

TOLERANCE = 0.01  # euro per litre
# Sample Mondays: one per year plus dates around big events
SAMPLE_DATES = ["2022-01-10", "2022-06-13", "2023-01-09", "2023-09-04",
                "2024-03-04", "2024-10-07", "2025-04-07", "2025-11-03",
                "2026-02-02", "2026-04-13", "2026-08-31"]


def check_today() -> pd.DataFrame:
    snap = sorted((ROOT / "data" / "raw" / "oggi").iterdir())[-1]
    prices, _ = read_daily((snap / "prezzo_alle_8.csv").read_bytes(), "prezzi")
    reg, _ = read_daily((snap / "anagrafica_impianti_attivi.csv").read_bytes(), "anagrafica")
    # The extraction date is on line 1: "Estrazione del YYYY-MM-DD"
    first = (snap / "prezzo_alle_8.csv").read_text(encoding="utf-8").splitlines()[0]
    extraction = pd.Timestamp(first.split()[-1])
    prov = pd.read_csv(ROOT / "data" / "reference" / "province.csv",
                       keep_default_na=False)

    p = prices[prices["carburante_raw"].isin(["Benzina", "Gasolio"])].copy()
    p["prezzo"] = pd.to_numeric(p["prezzo"])
    p["dt"] = pd.to_datetime(p["dt_comu"], format="%d/%m/%Y %H:%M:%S")
    p = p[p["is_self"].astype(int) == 1]
    p = p[(extraction - p["dt"].dt.normalize()).dt.days <= 8]
    reg = reg[reg["tipo_impianto"] != "Autostradale"]
    p = p.merge(reg[["id_impianto", "provincia"]], on="id_impianto")
    p = p.merge(prov[["sigla", "area_mimit"]], left_on="provincia", right_on="sigla")
    ours = (p.groupby(["area_mimit", "carburante_raw"])["prezzo"].mean()
            .rename("nostra_media").reset_index())

    mimit = pd.read_csv(snap / "media_regionale.csv", sep=";", skiprows=1,
                        keep_default_na=False)
    mimit.columns = ["area_mimit", "carburante_raw", "erogazione", "media_mimit"]
    mimit = mimit[mimit["erogazione"] == "SELF"]
    mimit["media_mimit"] = pd.to_numeric(mimit["media_mimit"], errors="coerce")
    df = mimit.merge(ours, on=["area_mimit", "carburante_raw"], how="left")
    df["differenza"] = df["nostra_media"] - df["media_mimit"]
    df["entro_1_cent"] = df["differenza"].abs() <= TOLERANCE
    df.insert(0, "snapshot", snap.name)
    return df


def check_weekly() -> pd.DataFrame:
    con = connect()
    daily = con.execute("""
        SELECT data, carburante,
               avg(prezzo) AS media_tutti,
               avg(prezzo) FILTER (WHERE recente = 1) AS media_recenti,
               avg(netto) FILTER (WHERE recente = 1) AS netto_recenti
        FROM pn WHERE is_self = 1
        GROUP BY 1, 2
    """).df()
    # The Bulletin value matches best the mean of the 7 days ending on Monday
    # (tested: Monday only, 5, 7 and 14-day windows, see DECISIONI.md)
    frames = []
    for fuel, g in daily.sort_values("data").groupby("carburante"):
        g = g.set_index("data").asfreq("D")
        g["media_7g"] = g["media_recenti"].rolling(7, min_periods=4).mean()
        g["netto_7g"] = g["netto_recenti"].rolling(7, min_periods=4).mean()
        g["carburante"] = fuel
        frames.append(g.reset_index())
    ours = pd.concat(frames)
    wob = load_oil_bulletin()
    df = ours.merge(wob, on=["data", "carburante"], how="inner")
    for col in ["media_tutti", "media_recenti", "media_7g"]:
        df[f"diff_{col}"] = df[col] - df["wob_con_tasse"]
    return df.sort_values(["carburante", "data"])


def main() -> None:
    qa = out_dir("qa")
    today = check_today()
    today.to_csv(qa / "sprint2_regioni_oggi.csv", index=False)
    print(f"A. Regional averages, snapshot {today['snapshot'].iloc[0]}")
    print(f"   areas compared: {today['nostra_media'].notna().sum()}, "
          f"within 1 cent: {today['entro_1_cent'].sum()}, "
          f"max abs diff: {today['differenza'].abs().max():.4f} euro")

    weekly = check_weekly()
    weekly.to_csv(qa / "sprint2_settimanale.csv", index=False)
    print("B. National self average vs Weekly Oil Bulletin (Mondays)")
    for col in ["media_tutti", "media_recenti", "media_7g"]:
        d = weekly[f"diff_{col}"]
        print(f"   {col:30s} mean diff {d.mean():+.4f}, mean abs {d.abs().mean():.4f}, "
              f"within 1 cent {(d.abs() <= TOLERANCE).mean():.0%} of {len(d)} Mondays")
    sample = weekly[weekly["data"].isin(pd.to_datetime(SAMPLE_DATES))]
    sample = sample.assign(data=sample["data"].dt.date)
    print(sample[["data", "carburante", "media_recenti", "media_7g", "wob_con_tasse",
                  "diff_media_recenti", "diff_media_7g"]]
          .round({"media_recenti": 4, "media_7g": 4, "wob_con_tasse": 4,
                  "diff_media_recenti": 4, "diff_media_7g": 4}).to_string(index=False))
    by_year = (weekly.assign(anno=weekly["data"].dt.year)
               .groupby(["carburante", "anno"])["diff_media_7g"]
               .agg(diff_media="mean",
                    diff_assoluta=lambda x: x.abs().mean(),
                    entro_1_cent=lambda x: (x.abs() <= TOLERANCE).mean()))
    print(by_year.round(4).to_string())


if __name__ == "__main__":
    main()
