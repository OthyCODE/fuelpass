"""Build the reference and support tables used by the analysis.

Outputs:
  data/reference/province.csv          province code -> province, region, MIMIT area
  data/clean/costi_giornalieri.parquet one row per calendar day: Brent in euro/litre,
                                       EIA New York Harbor gasoline and diesel spot
                                       prices in euro/litre (robustness) and excise
                                       duty (euro/litre) for each fuel
  data/clean/impianti.parquet          one row per station: brand, province,
                                       region, motorway flag, coordinates
  data/clean/marchi_periodi.parquet    one row per station and period with the
                                       same brand (brand of the day)

Formulas (CLAUDE.md):
  Brent euro/litre = Brent USD/barrel / EURUSD / 158.987   (litres per barrel)
  net price        = price / 1.22 - excise of the day (euro/litre)

Usage: python src/enrich.py   (needs src/download.py and src/clean.py first)
"""

import re
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "data" / "raw" / "external"
REF = ROOT / "data" / "reference"
CLEAN = ROOT / "data" / "clean"

START, END = "2022-01-01", "2026-09-30"
LITRES_PER_BARREL = 158.987
LITRES_PER_GALLON = 3.78541
VAT = 1.22

# ISTAT region name -> name used by MIMIT in its regional average file
MIMIT_AREA = {
    "Emilia-Romagna": "Emilia Romagna",
    "Friuli-Venezia Giulia": "Friuli Venezia Giulia",
    "Valle d'Aosta/Vallée d'Aoste": "Valle d'Aosta",
}
# Autonomous provinces have their own MIMIT average
MIMIT_AREA_BY_PROVINCE = {"BZ": "Bolzano", "TN": "Trento"}
# Old Sardinian provinces still present in 2022 data, not in today's ISTAT list
OLD_SARDINIA = {
    "OT": "Olbia-Tempio",
    "CI": "Carbonia-Iglesias",
    "VS": "Medio Campidano",
    "OG": "Ogliastra",
}


def build_province_table() -> pd.DataFrame:
    ist = pd.read_csv(EXT / "istat_comuni.csv", sep=";", encoding="latin-1",
                      dtype=str, keep_default_na=False)
    ist.columns = [re.sub(r"\s+", " ", c).strip() for c in ist.columns]
    prov_col = "Denominazione dell'Unità territoriale sovracomunale (valida a fini statistici)"
    t = (ist[["Sigla automobilistica", prov_col, "Denominazione Regione",
              "Ripartizione geografica"]]
         .drop_duplicates()
         .set_axis(["sigla", "provincia", "regione", "ripartizione"], axis=1))
    sard = t[t["regione"] == "Sardegna"].iloc[0]
    old = pd.DataFrame([{"sigla": s, "provincia": name, "regione": "Sardegna",
                         "ripartizione": sard["ripartizione"]}
                        for s, name in OLD_SARDINIA.items()])
    t = pd.concat([t, old], ignore_index=True)
    t["area_mimit"] = t["regione"].replace(MIMIT_AREA)
    t.loc[t["sigla"].isin(MIMIT_AREA_BY_PROVINCE), "area_mimit"] = \
        t["sigla"].map(MIMIT_AREA_BY_PROVINCE)
    t["area_mimit"] = t["area_mimit"].replace(
        {"Trentino-Alto Adige/Südtirol": None})
    assert t["sigla"].is_unique, "duplicate province codes"
    return t.sort_values("sigla").reset_index(drop=True)


def build_daily_costs() -> pd.DataFrame:
    days = pd.DataFrame({"data": pd.date_range(START, END, freq="D")})

    brent = pd.read_csv(EXT / "brent_fred.csv", keep_default_na=False)
    brent.columns = ["data", "brent_usd_bbl"]
    brent["data"] = pd.to_datetime(brent["data"])
    # FRED writes "." or empty for holidays: treat as missing
    brent["brent_usd_bbl"] = pd.to_numeric(brent["brent_usd_bbl"], errors="coerce")

    fx = pd.read_csv(EXT / "eurusd_ecb.csv", usecols=["TIME_PERIOD", "OBS_VALUE"])
    fx.columns = ["data", "eurusd"]
    fx["data"] = pd.to_datetime(fx["data"])

    # EIA spot prices of refined products (robustness check), USD per gallon
    products = []
    for fuel in ["benzina", "gasolio"]:
        sp = pd.read_csv(EXT / f"{fuel}_nyh_fred.csv", keep_default_na=False)
        sp.columns = ["data", f"{fuel}_nyh_usd_gal"]
        sp["data"] = pd.to_datetime(sp["data"])
        sp[f"{fuel}_nyh_usd_gal"] = pd.to_numeric(sp[f"{fuel}_nyh_usd_gal"], errors="coerce")
        products.append(sp)

    # Markets are closed on weekends and holidays: carry the last value forward
    # (a pump price on Sunday reflects the latest known cost)
    allx = pd.DataFrame({"data": pd.date_range("2021-10-01", END, freq="D")})
    allx = allx.merge(brent, on="data", how="left").merge(fx, on="data", how="left")
    for sp in products:
        allx = allx.merge(sp, on="data", how="left")
    allx["brent_osservato"] = allx["brent_usd_bbl"].notna()
    market = ["brent_usd_bbl", "eurusd", "benzina_nyh_usd_gal", "gasolio_nyh_usd_gal"]
    allx[market] = allx[market].ffill()
    df = days.merge(allx, on="data", how="left")
    df["brent_eur_l"] = df["brent_usd_bbl"] / df["eurusd"] / LITRES_PER_BARREL
    for fuel in ["benzina", "gasolio"]:
        df[f"{fuel}_nyh_eur_l"] = df[f"{fuel}_nyh_usd_gal"] / df["eurusd"] / LITRES_PER_GALLON

    acc = pd.read_csv(REF / "accise.csv", parse_dates=["data_inizio", "data_fine"])
    for fuel in ["benzina", "gasolio"]:
        col = f"accisa_{fuel}"
        df[col] = float("nan")
        for r in acc[acc["carburante"] == fuel].itertuples():
            mask = df["data"].between(r.data_inizio, r.data_fine)
            if df.loc[mask, col].notna().any():
                raise ValueError(f"Overlapping excise periods for {fuel} at {r.data_inizio}")
            df.loc[mask, col] = r.aliquota_eur_1000l / 1000  # euro per litre
        if df[col].isna().any():
            raise ValueError(f"Days without excise for {fuel}: "
                             f"{df.loc[df[col].isna(), 'data'].dt.date.tolist()[:5]}")
    if df[["brent_eur_l", "benzina_nyh_eur_l", "gasolio_nyh_eur_l"]].isna().any().any():
        raise ValueError("Missing Brent, product spot or EURUSD values")
    return df


def build_stations(prov: pd.DataFrame) -> pd.DataFrame:
    """One row per station with its attributes on the last day it appears."""
    con = duckdb.connect()
    con.register("prov", prov)
    q = f"""
    WITH reg AS (
        SELECT * FROM read_parquet('{CLEAN / "anagrafica" / "*.parquet"}')
    ),
    last AS (
        SELECT * FROM reg
        QUALIFY row_number() OVER (PARTITION BY id_impianto ORDER BY data DESC) = 1
    ),
    span AS (
        SELECT id_impianto, min(data) AS prima_data, max(data) AS ultima_data,
               count(*) AS giorni_in_anagrafica,
               max(CASE WHEN tipo_impianto = 'Autostradale' THEN 1 ELSE 0 END) AS autostrada_mai,
               count(DISTINCT bandiera) AS n_bandiere
        FROM reg GROUP BY id_impianto
    )
    SELECT l.id_impianto, l.bandiera, l.gestore, l.provincia AS sigla,
           p.provincia, p.regione, p.area_mimit, p.ripartizione,
           CASE WHEN l.tipo_impianto = 'Autostradale' THEN 1 ELSE 0 END AS autostrada,
           s.autostrada_mai, s.n_bandiere,
           l.latitudine, l.longitudine, l.comune,
           s.prima_data, s.ultima_data, s.giorni_in_anagrafica
    FROM last l JOIN span s USING (id_impianto)
    LEFT JOIN prov p ON p.sigla = l.provincia
    """
    return con.execute(q).df()


def build_brand_periods() -> pd.DataFrame:
    """One row per station and continuous period with the same brand.

    Used to give each price the brand the station had on that day (a station
    can change brand, e.g. from Esso to another company).
    """
    con = duckdb.connect()
    return con.execute(f"""
        WITH reg AS (
            SELECT id_impianto, data, bandiera,
                   CASE WHEN bandiera IS DISTINCT FROM
                        lag(bandiera) OVER (PARTITION BY id_impianto ORDER BY data)
                        THEN 1 ELSE 0 END AS nuovo
            FROM read_parquet('{CLEAN / "anagrafica" / "*.parquet"}')
        ),
        num AS (
            SELECT *, sum(nuovo) OVER (PARTITION BY id_impianto ORDER BY data) AS periodo
            FROM reg
        ),
        per AS (
            SELECT id_impianto, periodo, any_value(bandiera) AS bandiera,
                   min(data) AS dal, max(data) AS al, count(*) AS giorni
            FROM num GROUP BY id_impianto, periodo
        )
        -- valido_dal / valido_al cover all time without gaps: the first period also
        -- covers earlier days, each period lasts until the day before the next one
        SELECT *,
               CASE WHEN row_number() OVER w = 1 THEN DATE '1900-01-01'
                    ELSE CAST(dal AS DATE) END AS valido_dal,
               coalesce(CAST(lead(dal) OVER w AS DATE) - 1, DATE '2100-12-31') AS valido_al
        FROM per
        WINDOW w AS (PARTITION BY id_impianto ORDER BY dal)
        ORDER BY id_impianto, dal
    """).df()


def main() -> None:
    prov = build_province_table()
    prov.to_csv(REF / "province.csv", index=False)
    print(f"province.csv: {len(prov)} provinces")

    costs = build_daily_costs()
    costs.to_parquet(CLEAN / "costi_giornalieri.parquet", index=False)
    print(f"costi_giornalieri: {len(costs)} days, Brent euro/l "
          f"{costs['brent_eur_l'].min():.3f}-{costs['brent_eur_l'].max():.3f}")

    periods = build_brand_periods()
    periods.to_parquet(CLEAN / "marchi_periodi.parquet", index=False)
    changed = periods.groupby("id_impianto").size().gt(1).sum()
    print(f"marchi_periodi: {len(periods):,} periods, {changed:,} stations changed brand")

    st = build_stations(prov)
    st.to_parquet(CLEAN / "impianti.parquet", index=False)
    print(f"impianti: {len(st):,} stations, "
          f"{st['regione'].isna().sum()} without region, "
          f"{st['autostrada'].sum()} on motorways")
    missing = st.loc[st["regione"].isna(), "sigla"].value_counts()
    if len(missing):
        print("Province codes not matched:", missing.to_dict())


if __name__ == "__main__":
    main()
