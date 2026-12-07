"""Download MIMIT quarterly fuel price archives into data/raw (optionally extract one).

Source page:
https://www.mimit.gov.it/index.php/it/open-data/elenco-dataset/carburanti-archivio-prezzi

Also downloads Brent and EIA gasoline/diesel spot prices (FRED), EUR/USD (ECB), the EU Weekly Oil Bulletin, the
ISTAT municipality list and today's MIMIT snapshot (see EXTERNAL and TODAY).

Downloads every quarter from Q1 2022 to the last published one (prices + station
registry). Archives stay compressed: src/clean.py reads the CSVs inside them directly,
which saves about 12 GB of disk. Use --extract YYYY_Q to also unpack one quarter
for manual inspection (e.g. --extract 2022_1).
Re-runnable: files that already exist are not downloaded or extracted again.

Usage: python src/download.py [--extract 2022_1]
"""

import argparse
import tarfile
import time
from datetime import date
from pathlib import Path

import requests

BASE_URL = "https://opendatacarburanti.mise.gov.it/categorized"

# Dataset name used in the URL -> short local folder name
DATASETS = {
    "prezzo_alle_8": "prezzi",
    "anagrafica_impianti_attivi": "anagrafica",
}

# Quarters to download as (year, quarter): Q1 2022 .. Q3 2026, the last one
# listed on the MIMIT archive page on 2026-12-07.
FIRST, LAST = (2022, 1), (2026, 3)
QUARTERS = [
    (y, q)
    for y in range(FIRST[0], LAST[0] + 1)
    for q in range(1, 5)
    if FIRST <= (y, q) <= LAST
]

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
ATTEMPTS = 3  # tries per file before giving up

# Other sources, saved in data/raw/external (file name -> URL)
EXTERNAL = {
    # Brent spot price, USD per barrel, daily (FRED series DCOILBRENTEU)
    "brent_fred.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU",
    # EIA spot prices of refined products, USD per gallon, daily (via FRED):
    # New York Harbor conventional regular gasoline and ultra-low-sulfur diesel
    "benzina_nyh_fred.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGASNYH",
    "gasolio_nyh_fred.csv": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DDFUELNYH",
    # ECB reference exchange rate, US dollars per 1 euro, daily
    "eurusd_ecb.csv": (
        "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A"
        "?format=csvdata&startPeriod=2021-10-01"
    ),
    # EU Weekly Oil Bulletin: weekly prices with/without taxes and excise history
    "weekly_oil_bulletin.xlsx": (
        "https://energy.ec.europa.eu/document/download/"
        "906e60ca-8b6a-44e7-8589-652854d2fd3f_en"
        "?filename=Weekly_Oil_Bulletin_Prices_History_maticni_4web.xlsx"
    ),
    # ISTAT list of municipalities: province code -> region
    "istat_comuni.csv": (
        "https://www.istat.it/storage/codici-unita-amministrative/"
        "Elenco-comuni-italiani.csv"
    ),
}

# MIMIT files that only exist for "today" (used for the sprint 2 check).
# They are saved with the download date in the name, so each run keeps a snapshot.
TODAY = {
    "prezzo_alle_8": "https://www.mimit.gov.it/images/exportCSV/prezzo_alle_8.csv",
    "anagrafica_impianti_attivi": (
        "https://www.mimit.gov.it/images/exportCSV/anagrafica_impianti_attivi.csv"
    ),
    "media_regionale": (
        "https://www.mimit.gov.it/images/stories/carburanti/MediaRegionaleStradale.csv"
    ),
}


def download_file(url: str, dest: Path) -> None:
    """Download url to dest in chunks, skipping it if dest already exists."""
    if dest.exists():
        print(f"  already downloaded: {dest.name}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")  # avoid half-written files
    print(f"  downloading {url}")
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with requests.get(url, stream=True, timeout=60) as resp:
                resp.raise_for_status()
                with open(tmp, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 1024):
                        f.write(chunk)
            break
        except requests.RequestException as err:
            # Servers sometimes answer 503 for a while: wait and try again
            if attempt == ATTEMPTS:
                raise
            wait = 10 * attempt
            print(f"  attempt {attempt} failed ({err}); retrying in {wait}s")
            time.sleep(wait)
    tmp.rename(dest)
    print(f"  saved {dest} ({dest.stat().st_size / 1e6:.1f} MB)")


def extract_archive(archive: Path, out_dir: Path) -> None:
    """Extract a .tar.gz into out_dir, skipping it if out_dir is not empty."""
    if out_dir.exists() and any(out_dir.iterdir()):
        print(f"  already extracted: {out_dir}")
        return
    out_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tar:
        # filter="data" blocks unsafe paths (e.g. ../ or absolute) in the archive
        tar.extractall(out_dir, filter="data")
    n_files = sum(1 for p in out_dir.rglob("*") if p.is_file())
    print(f"  extracted {n_files} files into {out_dir}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--extract", help="quarter to unpack, e.g. 2022_1")
    args = parser.parse_args()
    for year, quarter in QUARTERS:
        name = f"{year}_{quarter}_tr"
        print(f"Quarter {quarter}-{year}")
        for remote_name, local_name in DATASETS.items():
            url = f"{BASE_URL}/{remote_name}/{year}/{name}.tar.gz"
            archive = RAW_DIR / local_name / f"{name}.tar.gz"
            download_file(url, archive)
            if args.extract == f"{year}_{quarter}":
                extract_archive(archive, RAW_DIR / local_name / name)

    print("External sources")
    for file_name, url in EXTERNAL.items():
        download_file(url, RAW_DIR / "external" / file_name)

    print("MIMIT snapshot of today")
    stamp = date.today().isoformat()
    for name, url in TODAY.items():
        download_file(url, RAW_DIR / "oggi" / stamp / f"{name}.csv")
    print("Done.")


if __name__ == "__main__":
    main()
