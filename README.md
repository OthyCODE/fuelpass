# FuelPass

Measuring how fast Italian petrol and diesel pump prices follow cost increases and decreases ("rockets and feathers"), using MIMIT open data.

Three questions, on daily prices of ~22,000 Italian fuel stations (January 2022 – September 2026):

1. **Rockets and feathers.** Do pump prices follow oil price increases faster than decreases? Does this differ by brand, province and road type?
2. **Excise cuts.** How much of the 2022 and 2026 excise duty cuts reached the pump?
3. **Average-price sign.** Since 1 August 2023 stations must display the regional average price. Did price dispersion change?

## What the data show

Full results with tables: [`docs/risultati.md`](docs/risultati.md). Interactive dashboard: `streamlit run app/app.py`.

1. **Rockets and feathers.** Over 2022–2026, diesel prices followed Brent increases faster than decreases. After 7 days the gap is +0.75 cents per cent of cost (95% interval +0.26 to +1.33), and decreases catch up after about two weeks. On the calmer 2023–2025 period alone the asymmetry is not distinguishable from zero, for both fuels and every brand. The asymmetry therefore comes from the crisis years, when wholesale diesel moved away from crude oil. Robustness check: with the refined-product spot price (EIA, New York Harbor) as cost instead of Brent, the 2022 asymmetry shrinks by about 60% but does not disappear (diesel +1.05 → +0.40, petrol +0.71 → +0.30 cents at 7 days).
2. **Excise cuts.** Large cuts reached the pump almost in full within a few days once oil costs are accounted for (2022: 98% after 7 days). The March 2026 cut looks only half passed on in raw data, because crude oil rose by about 70% in the same weeks. With that rise taken into account the estimate is 89–98%. Diesel-only changes in 2026: 48–77% after 7 days (difference-in-differences). Each event comes with bootstrap intervals and a pre-trend check: the 18 September 2026 change fails it and is not reliable.
3. **Average-price sign (August 2023).** No robust change in price dispersion: the sign of the estimate depends on the time window.

## Data

- **MIMIT** (Italian Ministry of Enterprises) open data: prices posted at 8:00 by every station, and the station registry. 38 quarterly archives, 160.7 million price rows (118.6 million petrol and diesel rows after cleaning).
- **Brent** crude (FRED, DCOILBRENTEU), **EIA spot prices** of New York Harbor gasoline and diesel (FRED, DGASNYH and DDFUELNYH) and the **EUR/USD** rate (ECB).
- **Excise duties**: [`data/reference/accise.csv`](data/reference/accise.csv), built by hand from the legal acts and checked against the EU Weekly Oil Bulletin.
- **EU Weekly Oil Bulletin**: official weekly Italian prices with and without taxes, used for validation.

## Validation

| Check | Result |
|---|---|
| Active stations per day | ~22,000 (expected ~20,000) |
| Our regional self-service averages vs MIMIT's published averages, same day | 42 of 42 within 1 cent (largest gap 0.37 cents) |
| Our national average vs EU Weekly Oil Bulletin, every Monday | within 1 cent in 86% of 492 weeks (90–100% in 2023–2025) |
| Our net price vs weekly industrial price | within 1 cent in 87–91% of weeks, correlation 0.997+ |

Details in [`docs/dati.md`](docs/dati.md) and `outputs/qa/`. Every methodological choice, with the alternative discarded and the reason, is in [`DECISIONI.md`](DECISIONI.md) (Italian). Method and limits: [`docs/metodo.md`](docs/metodo.md).

## How to run

Requires Python 3.12, about 3 GB of disk for the raw archives and 1–2 hours for the first download.

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python src/download.py          # MIMIT archives + Brent, EUR/USD, Oil Bulletin, ISTAT
python src/inspect_raw.py       # structure of every archive -> outputs/qa/inspect_raw.md
python src/clean.py             # one Parquet file per quarter in data/clean
python src/enrich.py            # provinces, daily costs and excise, station table

python src/analysis/check_sprint2.py      # averages vs MIMIT and Oil Bulletin
python src/analysis/check_sprint3.py      # net price vs industrial price
python src/analysis/rockets_feathers.py   # asymmetric error correction models
python src/analysis/accise_passthrough.py # excise pass-through
python src/analysis/cartello.py           # dispersion around 1 August 2023

streamlit run app/app.py
```

Every script can be re-run: files that already exist are not downloaded or rebuilt again. The app reads only the small files in `outputs/`, so it runs without the raw data.

## Structure

```
src/download.py        downloads (skips files already present)
src/inspect_raw.py     checks separators, headers, fuel names, missing days
src/clean.py           reads the CSVs inside the .tar.gz, one quarter at a time
src/enrich.py          provinces, daily costs and excise, station attributes
src/analysis/          checks and the three analyses (DuckDB on Parquet)
app/app.py             Streamlit dashboard
data/reference/        hand-built tables (on GitHub)
data/raw, data/clean   large files (not on GitHub)
outputs/               results and quality checks
```

## A note on interpretation

An asymmetry in price adjustment does not prove collusion. Inventories bought at older prices, local competition, drivers' search costs and costs not in the model can produce the same pattern. The results describe what the data show. They do not single out any station or brand.
