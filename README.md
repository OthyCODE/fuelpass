# FuelPass

Measuring how fast Italian petrol and diesel pump prices follow cost increases and decreases ("rockets and feathers"), using MIMIT open data.

**Live app: [fuelpass-italia.streamlit.app](https://fuelpass-italia.streamlit.app/)** · by Othman Niass ([LinkedIn](https://www.linkedin.com/in/othman-niass))

[![FuelPass app, first page](docs/img/app_home.png)](https://fuelpass-italia.streamlit.app/)

Three questions, on daily prices of ~22,000 Italian fuel stations (January 2022 – September 2026):

1. **Rockets and feathers.** Do pump prices follow oil price increases faster than decreases? Does this differ by brand, province and road type?
2. **Excise cuts.** How much of the 2022 and 2026 excise duty cuts reached the pump?
3. **Average-price sign.** Since 1 August 2023 stations must display the regional average price. Did price dispersion change?

## What the data show

Full results with tables: [`docs/risultati.md`](docs/risultati.md). Interactive dashboard: `streamlit run app/app.py`.

1. **Rockets and feathers.** Over 2022–2026, diesel prices followed Brent increases faster than decreases. After 7 days the gap is +0.75 cents per cent of cost (95% interval +0.26 to +1.33), and decreases catch up after about two weeks. On the calmer 2023–2025 period alone the asymmetry is not distinguishable from zero, for both fuels and every brand. The asymmetry therefore comes from the crisis years, when wholesale diesel moved away from crude oil. Robustness check: with the refined-product spot price (EIA, New York Harbor) as cost instead of Brent, the 2022 asymmetry shrinks by about 60% but does not disappear (diesel +1.05 → +0.40, petrol +0.70 → +0.30 cents at 7 days).
2. **Excise changes.** Only events where prices were not already moving in the week before are main results (pre-trend check). Among those, increases reached the pump in full or almost within 7 days: 95–102% when the 2022 cuts ended (1 January 2023), 94–96% for petrol on 2 May 2026. The cuts that pass are small: 69–84% for petrol on 1 January 2026, 59% for diesel on 28 July 2026 (difference-in-differences). No diesel-only change passes the check with all three methods over 7 days; the estimates that do pass range from about one third to three quarters. **Read with caution:** the two large cuts (March 2022, "98% after 7 days" once oil costs are accounted for; March 2026, 89–98%) fail the check, because prices were already moving in the days before.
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

### Deploy on Streamlit Community Cloud

The app reads only the small files in `outputs/` and `docs/metodo.md`, so it runs without `data/`. On share.streamlit.io choose this repository, branch `main`, main file `app/app.py`, and Python 3.12 under Advanced settings.

### Static version (Netlify)

`src/build_site.py` turns the same app into a static website in `site/`: it runs `app/app.py` with a stand-in for Streamlit that writes HTML, tables and chart data for every selector state, so every number is the one the app shows. Plotly.js, the fonts and the world map are copied into `site/`, so the page loads nothing from other servers.

```
.venv/bin/python src/build_site.py
cd site && python -m http.server 8000   # open http://localhost:8000
```

To publish, drag the `site/` folder (or a zip of its contents) onto Netlify's "Deploy manually" page, or connect the repository with publish directory `site` and no build command.

## Structure

```
src/download.py        downloads (skips files already present)
src/inspect_raw.py     checks separators, headers, fuel names, missing days
src/clean.py           reads the CSVs inside the .tar.gz, one quarter at a time
src/enrich.py          provinces, daily costs and excise, station attributes
src/analysis/          checks and the three analyses (DuckDB on Parquet)
app/app.py             Streamlit dashboard
app/theme.py           colours, chart template and page style of the dashboard
src/build_site.py      builds the static website in site/ from app/app.py
src/site_assets/       CSS and JavaScript of the static website
site/                  static website, ready for Netlify (generated)
.streamlit/config.toml dashboard theme
data/reference/        hand-built tables (on GitHub)
data/raw, data/clean   large files (not on GitHub)
outputs/               results and quality checks
```

## A note on interpretation

An asymmetry in price adjustment does not prove collusion. Inventories bought at older prices, local competition, drivers' search costs and costs not in the model can produce the same pattern. The results describe what the data show. They do not single out any station or brand.
