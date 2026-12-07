"""Shared helpers for the analysis scripts.

connect() opens an in-memory DuckDB database with these views over the Parquet
files (nothing is loaded in memory until a query runs):

  prezzi   cleaned prices, one row per station x fuel x self/served x day
  impianti one row per station (brand, province, region, motorway flag)
  costi    one row per day (Brent euro/litre, excise per fuel)
  pn       prices joined with station data and costs, with:
             accisa      excise of the day, euro/litre
             netto       price / 1.22 - accisa (CLAUDE.md formula)
             giorni_comu days between the file date and the last communication
             recente     1 if the price was communicated in the last 8 days
                         (same rule MIMIT uses for its averages)
"""

from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "outputs"
VAT = 1.22
MAX_DAYS_SINCE_UPDATE = 8

# Brands shown separately; every other brand is grouped (see DECISIONI.md)
N_TOP_BRANDS = 8


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute(f"""
        CREATE VIEW prezzi AS
        SELECT * FROM read_parquet('{CLEAN / "prezzi" / "*.parquet"}');
        CREATE VIEW impianti AS
        SELECT * FROM read_parquet('{CLEAN / "impianti.parquet"}');
        CREATE VIEW costi AS
        SELECT * FROM read_parquet('{CLEAN / "costi_giornalieri.parquet"}');
    """)
    top = con.execute(f"""
        SELECT bandiera FROM impianti
        WHERE bandiera NOT IN ('Pompe Bianche')
        GROUP BY 1 ORDER BY count(*) DESC LIMIT {N_TOP_BRANDS}
    """).fetchall()
    top_list = ", ".join("'" + b[0].replace("'", "''") + "'" for b in top)
    con.execute(f"""
        CREATE VIEW pn AS
        SELECT p.data, p.id_impianto, p.carburante, p.is_self, p.prezzo,
               date_diff('day', CAST(p.dt_comu AS DATE), CAST(p.data AS DATE)) AS giorni_comu,
               CASE WHEN date_diff('day', CAST(p.dt_comu AS DATE), CAST(p.data AS DATE))
                         <= {MAX_DAYS_SINCE_UPDATE} THEN 1 ELSE 0 END AS recente,
               CASE p.carburante WHEN 'benzina' THEN c.accisa_benzina
                                 ELSE c.accisa_gasolio END AS accisa,
               p.prezzo / {VAT} - (CASE p.carburante WHEN 'benzina' THEN c.accisa_benzina
                                   ELSE c.accisa_gasolio END) AS netto,
               c.brent_eur_l,
               i.bandiera,
               CASE WHEN i.bandiera IN ({top_list}) OR i.bandiera = 'Pompe Bianche'
                    THEN i.bandiera ELSE 'Altri marchi' END AS marchio,
               i.sigla, i.provincia, i.regione, i.area_mimit, i.autostrada
        FROM prezzi p
        JOIN costi c ON c.data = p.data
        LEFT JOIN impianti i ON i.id_impianto = p.id_impianto
    """)
    return con


def out_dir(name: str) -> Path:
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_oil_bulletin() -> "pd.DataFrame":
    """Italy weekly prices from the EU Weekly Oil Bulletin, euro/litre.

    Columns: data (bulletin Monday), carburante, wob_con_tasse, wob_senza_tasse,
    wob_accisa_implicita = con_tasse / 1.22 - senza_tasse.
    """
    import pandas as pd

    path = ROOT / "data" / "raw" / "external" / "weekly_oil_bulletin.xlsx"
    frames = []
    for sheet, name in [("Prices with taxes", "wob_con_tasse"),
                        ("Prices wo taxes", "wob_senza_tasse")]:
        raw = pd.read_excel(path, sheet_name=sheet, header=0)
        prefix = "IT_price_with_tax_" if "with" in sheet else "IT_price_wo_tax_"
        df = raw.iloc[2:, [0]].copy()  # rows 0-1 are labels and units
        df.columns = ["data"]
        for fuel, col in [("benzina", "euro95"), ("gasolio", "diesel")]:
            df[fuel] = pd.to_numeric(raw.iloc[2:][prefix + col], errors="coerce") / 1000
        df = df.melt(id_vars="data", var_name="carburante", value_name=name)
        df["data"] = pd.to_datetime(df["data"], errors="coerce")
        frames.append(df.dropna())
    wob = frames[0].merge(frames[1], on=["data", "carburante"])
    wob["wob_accisa_implicita"] = wob["wob_con_tasse"] / VAT - wob["wob_senza_tasse"]
    return wob.sort_values(["carburante", "data"]).reset_index(drop=True)
