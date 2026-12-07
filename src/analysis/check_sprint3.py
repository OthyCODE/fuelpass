"""Sprint 3 check: is our net price consistent with the weekly industrial price?

The industrial price (prezzo industriale) is the consumer price without excise
and VAT. Italy sends its weekly value to the EU Weekly Oil Bulletin ("Prices wo
taxes"). We compare it, on every Monday, with our national average net price
(self service, price / 1.22 - excise of the day), averaged over the 7 days
ending on that Monday (the alignment that fits best, see check_sprint2.py).

Second check on the excise table: the Bulletin implies an excise rate
(price with taxes / 1.22 - price without taxes). On each Monday it should equal
the rate in data/reference/accise.csv.

Outputs: outputs/qa/sprint3_netto_settimanale.csv
Usage: python src/analysis/check_sprint3.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from analysis.common import connect, load_oil_bulletin, out_dir  # noqa: E402


def main() -> None:
    con = connect()
    daily = con.execute("""
        SELECT data, carburante, avg(netto) AS netto_giorno,
               any_value(accisa) AS accisa_tabella
        FROM pn WHERE is_self = 1 AND recente = 1
        GROUP BY 1, 2
    """).df()
    # Same alignment as the sprint 2 check: mean of the 7 days ending on Monday
    frames = []
    for fuel, g in daily.sort_values("data").groupby("carburante"):
        g = g.set_index("data").asfreq("D")
        g["netto_nostro"] = g["netto_giorno"].rolling(7, min_periods=4).mean()
        g["carburante"] = fuel
        frames.append(g.reset_index())
    ours = pd.concat(frames)
    wob = load_oil_bulletin()
    df = ours.merge(wob, on=["data", "carburante"], how="inner").sort_values(
        ["carburante", "data"])
    df["diff_netto"] = df["netto_nostro"] - df["wob_senza_tasse"]
    df["diff_accisa"] = df["accisa_tabella"] - df["wob_accisa_implicita"]
    df.to_csv(out_dir("qa") / "sprint3_netto_settimanale.csv", index=False)

    for fuel, g in df.groupby("carburante"):
        corr = g["netto_nostro"].corr(g["wob_senza_tasse"])
        corr_d = g["netto_nostro"].diff().corr(g["wob_senza_tasse"].diff())
        print(f"{fuel}: {len(g)} Mondays | net price diff mean {g['diff_netto'].mean():+.4f}, "
              f"mean abs {g['diff_netto'].abs().mean():.4f}, within 1 cent "
              f"{(g['diff_netto'].abs() <= 0.01).mean():.0%} | corr levels {corr:.4f}, "
              f"corr weekly changes {corr_d:.4f}")
        bad = g[g["diff_accisa"].abs() > 0.0005]
        print(f"   excise table differs from Bulletin on {len(bad)} Mondays: "
              f"{bad['data'].dt.date.tolist()}")
    by_year = df.assign(anno=df["data"].dt.year).groupby(["carburante", "anno"])[
        "diff_netto"].agg(["mean", lambda x: x.abs().mean()]).round(4)
    by_year.columns = ["diff_media", "diff_media_assoluta"]
    print(by_year.to_string())


if __name__ == "__main__":
    main()
