"""Clean MIMIT quarterly archives into one Parquet file per quarter.

Reads the daily CSVs directly from data/raw/{prezzi,anagrafica}/YYYY_Q_tr.tar.gz
(no extraction on disk), one quarter at a time, and writes:
  data/clean/prezzi/YYYY_Q.parquet      petrol and diesel prices, one row per
                                        station x fuel x self/served x day
  data/clean/anagrafica/YYYY_Q.parquet  station registry, one row per station x day
Every row removed is counted in outputs/qa/clean_log.csv.

Steps for each daily file:
  1. skip the "Estrazione del ..." line(s) and find the header (idImpianto...);
  2. detect the separator (';' until early 2026, then '|');
  3. decode real HTML entities such as &#039; (they contain ';');
  4. rename columns to one schema (unknown header -> error, never a guess);
  5. registry only: repair rows with the separator inside a text field;
  6. drop the rows with a wrong number of fields that cannot be repaired.
Prices only: keep plain "Benzina" and "Gasolio", parse dtComu (two formats),
drop prices outside 1.00-3.00 euro/litre and duplicates (some archives contain
the same day twice, e.g. 2022-07-08: the latest communication is kept).

Usage: python src/clean.py            (skips quarters already cleaned)
       python src/clean.py --force    (rebuilds everything)
"""

import argparse
import html
import re
import tarfile
from datetime import date
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"
LOG_FILE = ROOT / "outputs" / "qa" / "clean_log.csv"

# Raw column name (lower case, no spaces) -> name in our schema
COLUMNS = {
    "idimpianto": "id_impianto",
    "desccarburante": "carburante_raw",
    "prezzo": "prezzo",
    "isself": "is_self",
    "dtcomu": "dt_comu",
    "gestore": "gestore",
    "bandiera": "bandiera",
    "tipoimpianto": "tipo_impianto",
    "nomeimpianto": "nome_impianto",
    "indirizzo": "indirizzo",
    "comune": "comune",
    "provincia": "provincia",
    "latitudine": "latitudine",
    "longitudine": "longitudine",
}
EXPECTED = {
    "prezzi": ["id_impianto", "carburante_raw", "prezzo", "is_self", "dt_comu"],
    "anagrafica": ["id_impianto", "gestore", "bandiera", "tipo_impianto",
                   "nome_impianto", "indirizzo", "comune", "provincia",
                   "latitudine", "longitudine"],
}
# Fuel names kept (exact match, see DECISIONI.md) -> our label
FUELS = {"Benzina": "benzina", "Gasolio": "gasolio"}
PRICE_MIN, PRICE_MAX = 1.00, 3.00

# Values of "Tipo Impianto" (used to repair rows, see repair_registry_row)
STATION_TYPES = {"Stradale", "Autostradale", "Altro", "Strada Statale"}

# Real HTML entities only. "BAR&C;" is not an entity: there ';' is a separator.
ENTITY = re.compile(r"&#\d+;|&#x[0-9a-fA-F]+;|&(?:amp|quot|apos|lt|gt|nbsp);")


def fix_entities(text: str, sep: str) -> str:
    """Decode HTML entities; a decoded separator becomes a space."""
    def repl(m: re.Match) -> str:
        char = html.unescape(m.group(0))
        return " " if char == sep else char
    return ENTITY.sub(repl, text)


def read_daily(raw: bytes, kind: str) -> tuple[pd.DataFrame, int]:
    """Parse one daily CSV. Returns (table of strings, rows with wrong field count)."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    lines = text.splitlines()
    # The header is the first line starting with idImpianto. Usually it is line 2,
    # but some files repeat the "Estrazione del ..." line (e.g. 2024-12-30).
    h = next(i for i, line in enumerate(lines[:5]) if line.startswith("idImpianto"))
    header = lines[h]
    sep = "|" if header.count("|") > header.count(";") else ";"
    names = []
    for col in header.split(sep):
        key = col.strip().lower().replace(" ", "")
        if key not in COLUMNS:
            raise ValueError(f"Unknown column {col!r} in header {header!r}")
        names.append(COLUMNS[key])
    if names != EXPECTED[kind]:
        raise ValueError(f"Unexpected columns {names} for {kind}")
    body = fix_entities("\n".join(lines[h + 1:]), sep)
    rows, bad, repaired = [], 0, 0
    for line in body.split("\n"):
        if not line:
            continue
        parts = line.split(sep)
        if len(parts) == len(names):
            rows.append(parts)
            continue
        fixed = repair_registry_row(parts, sep) if kind == "anagrafica" else None
        if fixed:
            rows.append(fixed)
            repaired += 1
        else:
            bad += 1
    df = pd.DataFrame(rows, columns=names)
    df.attrs["repaired"] = repaired
    return df, bad


def repair_registry_row(parts: list[str], sep: str) -> list[str] | None:
    """Rebuild a registry row that has the separator inside a text field.

    Since 2026 many names contain ' | gestori.prezzibenzina.it'; before, some
    addresses or operator names contain ';'. Safe anchors: the id is the first
    field, the last four are comune, provincia, latitudine, longitudine, and the
    station type has few possible values. The brand is the field before the type.
    """
    if len(parts) <= 10:
        return None
    for i in range(2, len(parts) - 5):
        if parts[i].strip() in STATION_TYPES:
            middle = parts[i + 1:-4]          # name and address
            if not middle:
                return None
            return [parts[0], sep.join(parts[1:i - 1]), parts[i - 1], parts[i],
                    middle[0], sep.join(middle[1:])] + parts[-4:]
    return None


def day_from_name(name: str) -> date:
    """'prezzo_alle_8-20220101.csv' -> date(2022, 1, 1)."""
    d = re.search(r"(\d{8})\.csv$", name)[1]
    return date(int(d[:4]), int(d[4:6]), int(d[6:]))


def read_quarter(archive: Path, kind: str) -> tuple[pd.DataFrame, dict]:
    """Read all daily files of one archive into one table, with row counts."""
    frames, log = [], {"files": 0, "rows_raw": 0, "rows_bad_fields": 0}
    with tarfile.open(archive, "r:gz") as tar:
        for member in tar:
            if not (member.isfile() and member.name.endswith(".csv")):
                continue
            df, bad = read_daily(tar.extractfile(member).read(), kind)
            log["rows_raw"] += len(df) + bad  # all rows, before any filter
            if kind == "prezzi":
                df = df[df["carburante_raw"].isin(FUELS)]  # shrink early
            df.insert(0, "data", day_from_name(member.name))
            log["files"] += 1
            log["rows_bad_fields"] += bad
            log["rows_repaired"] = log.get("rows_repaired", 0) + df.attrs.get("repaired", 0)
            frames.append(df)
    return pd.concat(frames, ignore_index=True), log


def clean_prices(df: pd.DataFrame, log: dict) -> pd.DataFrame:
    log["rows_benzina_gasolio"] = len(df)
    df["carburante"] = df["carburante_raw"].map(FUELS)
    df["id_impianto"] = pd.to_numeric(df["id_impianto"], errors="coerce").astype("Int64")
    df["prezzo"] = pd.to_numeric(df["prezzo"], errors="coerce")
    df["is_self"] = pd.to_numeric(df["is_self"], errors="coerce").astype("Int8")
    # Two formats in the archive: 21/12/2022 13:30:08 and (from late Dec 2022
    # in some files) 2022-12-21 13:30:08
    dt = pd.to_datetime(df["dt_comu"], format="%d/%m/%Y %H:%M:%S", errors="coerce")
    iso = pd.to_datetime(df["dt_comu"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
    df["dt_comu"] = dt.fillna(iso)
    bad = df[["id_impianto", "prezzo", "is_self", "dt_comu"]].isna().any(axis=1)
    log["rows_unparsable"] = int(bad.sum())
    df = df[~bad]
    out = ~df["prezzo"].between(PRICE_MIN, PRICE_MAX)
    log["rows_out_of_range"] = int(out.sum())
    for fuel in FUELS.values():
        log[f"rows_out_of_range_{fuel}"] = int((out & (df["carburante"] == fuel)).sum())
    df = df[~out]
    # A station can appear twice for the same fuel/mode/day: keep the latest price
    key = ["data", "id_impianto", "carburante", "is_self"]
    df = df.sort_values("dt_comu")
    dup = df.duplicated(key, keep="last")
    log["rows_duplicates"] = int(dup.sum())
    df = df[~dup]
    df["data"] = pd.to_datetime(df["data"])
    log["rows_final"] = len(df)
    return df[["data", "id_impianto", "carburante", "is_self", "prezzo",
               "dt_comu"]].sort_values(key).reset_index(drop=True)


def clean_registry(df: pd.DataFrame, log: dict) -> pd.DataFrame:
    df["id_impianto"] = pd.to_numeric(df["id_impianto"], errors="coerce").astype("Int64")
    for col in ["latitudine", "longitudine"]:
        df[col] = pd.to_numeric(df[col].str.replace(",", "."), errors="coerce")
    for col in ["gestore", "bandiera", "tipo_impianto", "nome_impianto",
                "indirizzo", "comune", "provincia"]:
        df[col] = df[col].str.strip()
    bad = df["id_impianto"].isna()
    log["rows_unparsable"] = int(bad.sum())
    df = df[~bad]
    dup = df.duplicated(["data", "id_impianto"], keep="last")
    log["rows_duplicates"] = int(dup.sum())
    df = df[~dup]
    df["data"] = pd.to_datetime(df["data"])
    log["rows_final"] = len(df)
    return df.reset_index(drop=True)


def save_log(log: dict) -> None:
    """Add or replace one quarter in the cleaning log (written after each quarter)."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logs = pd.read_csv(LOG_FILE) if LOG_FILE.exists() else pd.DataFrame()
    logs = pd.concat([logs, pd.DataFrame([log])], ignore_index=True)
    logs = logs.drop_duplicates(["dataset", "quarter"], keep="last")
    logs.sort_values(["dataset", "quarter"]).to_csv(LOG_FILE, index=False)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    done = set()
    if LOG_FILE.exists() and not args.force:
        logged = pd.read_csv(LOG_FILE, dtype={"quarter": str})
        done = set(zip(logged["dataset"], logged["quarter"]))
    for kind in ["prezzi", "anagrafica"]:
        (CLEAN_DIR / kind).mkdir(parents=True, exist_ok=True)
        for archive in sorted((RAW_DIR / kind).glob("*_tr.tar.gz")):
            quarter = archive.name[:6]  # e.g. 2022_1
            out = CLEAN_DIR / kind / f"{quarter}.parquet"
            # A quarter counts as done only if both the file and its log exist
            if out.exists() and (kind, quarter) in done:
                print(f"{kind} {quarter}: already cleaned")
                continue
            df, log = read_quarter(archive, kind)
            df = clean_prices(df, log) if kind == "prezzi" else clean_registry(df, log)
            df.to_parquet(out, index=False)
            log = {"dataset": kind, "quarter": quarter, **log}
            save_log(log)
            print(f"{kind} {quarter}: {log}")
    print(f"Log in {LOG_FILE}")

if __name__ == "__main__":
    main()
