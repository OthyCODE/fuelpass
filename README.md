# FuelPass

How fast do Italian pump prices follow oil costs up and down, and how much of each excise change reaches drivers? An analysis of 160 million daily prices from ~22,000 stations, January 2022 – September 2026.

[![Live site](https://img.shields.io/badge/live%20site-fuelpass--italia.netlify.app-FF6A3D)](https://fuelpass-italia.netlify.app/) [![Python 3.12](https://img.shields.io/badge/python-3.12-338CED)](https://www.python.org/downloads/release/python-3120/) [![License: MIT](https://img.shields.io/badge/license-MIT-0FA898)](LICENSE) [![Data: MIMIT open data](https://img.shields.io/badge/data-MIMIT%20open%20data-9887EF)](https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti)

**[Open the live site →](https://fuelpass-italia.netlify.app/)** &nbsp;·&nbsp; [Streamlit version](https://fuelpass-italia.streamlit.app/)

[![FuelPass, first page of the live site](docs/img/app_home.png)](https://fuelpass-italia.netlify.app/)

## Key findings

| Question | What the data show (self service, 7 days after the change) |
|---|---|
| **Rockets and feathers:** do prices follow oil-cost rises faster than falls? | **Diesel: yes, over 2022–2026.** After a 1-cent rise in crude, the price before taxes has moved **0.75 cents more** than after a 1-cent fall (95% interval +0.26 to +1.33). In the calmer 2023–2025 the gap is +0.12, not distinguishable from zero. Petrol: +0.38, not distinguishable from zero. With refined-product prices instead of crude, the diesel gap shrinks by about 65% (+0.75 → +0.26): most of it is refining margins. |
| **Excise changes:** how much reaches the pump? | **95%–102%** of the +18.3-cent diesel tax increase of 1 January 2023 (end of the 2022 cuts) reached the pump within 7 days. The large cuts of March 2022 and March 2026 fail the pre-trend check (prices were already moving), so their estimates are shown with caution. |
| **Average-price sign (August 2023):** did price dispersion change? | **No robust effect.** Diesel: −0.48 cents comparing ±6 months, −0.01 cents comparing ±12 months. Petrol: −0.26 and +0.95. The result depends on the window chosen. |

Full results and tables: [`docs/risultati.md`](docs/risultati.md).

## Why it matters

Fuel prices weigh on every household and business, and Italy cut fuel excise duties in 2022 and again in 2026. Whether prices fall as quickly as they rise, and whether tax cuts actually reach drivers, is a question about competition and about how well public money is spent. Daily station-level open data make it possible to measure it instead of guessing.

## Data

| Source | What |
|---|---|
| [MIMIT](https://www.mimit.gov.it/index.php/it/open-data/elenco-dataset/carburanti-archivio-prezzi) (Italian Ministry of Enterprises and Made in Italy) | prices posted at 8:00 by every station, and the station registry: 38 quarterly archives, 160.7 million rows (118.6 million petrol and diesel rows after cleaning) |
| [FRED](https://fred.stlouisfed.org/series/DCOILBRENTEU) | Brent crude (DCOILBRENTEU); New York Harbor gasoline and diesel spot prices from the EIA (DGASNYH, DDFUELNYH) |
| [European Central Bank](https://data.ecb.europa.eu/) | EUR/USD reference rate |
| [`data/reference/accise.csv`](data/reference/accise.csv) | excise duties, built by hand from the legal acts |
| EU Weekly Oil Bulletin | official weekly Italian prices with and without taxes, used for validation |

**Data licence.** The fuel price data are published by MIMIT under the [Italian Open Data License 2.0 (IODL 2.0)](https://www.dati.gov.it/iodl/2.0/), which allows reuse with attribution. Source: *Ministero delle Imprese e del Made in Italy – open data, prezzi carburanti*. The other series belong to their providers, cited above. The raw data are not stored in this repository: [`src/download.py`](src/download.py) downloads them. The MIT licence of this repository covers the code only.

## Method

In plain words (full details in [`docs/metodo.md`](docs/metodo.md)):

- **Cleaning.** Plain petrol and diesel only, self service and served kept apart. Prices outside 1.00–3.00 €/l are removed (about 0.4% of rows). The net price is the pump price without VAT and without the excise duty of the day.
- **Rockets and feathers.** An asymmetric error-correction model (Borenstein, Cameron and Gilbert, 1997): the daily change of the net price reacts separately to recent rises and falls of the Brent cost in euro per litre. From the model we simulate the reaction to a +1 and a −1 cent cost change; the difference is the asymmetry, with 95% intervals. Estimated by fuel, brand, province and road type, and checked on 2023–2025 only and with refined-product prices as cost.
- **Excise pass-through.** The same stations are followed around every excise change with three methods: raw change, change net of the oil-cost movement, and difference-in-differences with the other fuel as control. A pre-trend check flags events where prices were already moving.
- **Average-price sign.** Price dispersion inside provinces before and after 1 August 2023, controlling for a trend, Brent level and volatility, plus a province panel.

Every choice (filters, thresholds, methods), with the alternative discarded and the reason, is logged in [`DECISIONI.md`](DECISIONI.md) (Italian).

## Validation

| Check | Result |
|---|---|
| Active stations per day | ~22,000 (expected ~20,000) |
| Our regional self-service averages vs MIMIT's published averages, same day | 42 of 42 within 1 cent (largest gap 0.37 cents) |
| Our national average vs EU Weekly Oil Bulletin, every Monday | within 1 cent in 86% of 492 weeks (90–100% in 2023–2025) |
| Our net price vs weekly industrial price | within 1 cent in 87–91% of weeks, correlation 0.997+ |

Details in [`docs/dati.md`](docs/dati.md) and [`outputs/qa/`](outputs/qa/).

## Limitations

- **An asymmetry does not prove collusion.** Inventories bought at older prices, local competition, drivers' search costs and costs outside the model can produce the same pattern. The results describe what the data show; they do not single out any station or brand.
- **Brent is a proxy for cost.** Italian stations buy refined products at Mediterranean wholesale prices (Platts), which are not free. New York Harbor prices are closer but come from another market.
- **Events overlap.** Excise changes coincide with oil-price moves and, in 2026, with each other. The bootstrap intervals ignore shocks common to all stations, so they understate uncertainty.
- **The 2023 sign** started together with other changes (station checks, summer demand): before/after differences cannot isolate its effect.
- Prices are those **posted at 8:00**; missing days in the MIMIT archive are left missing.

## Project structure

```
fuelpass/
├── src/
│   ├── download.py        downloads MIMIT archives and cost series (skips files already present)
│   ├── inspect_raw.py     checks separators, headers and fuel names of every archive
│   ├── clean.py           reads the archives one quarter at a time, writes Parquet
│   ├── enrich.py          adds provinces, daily costs, excise and station attributes
│   ├── analysis/          validation checks and the three analyses (DuckDB on Parquet)
│   ├── build_site.py      builds the static website in site/ from the app
│   └── site_assets/       CSS and JavaScript of the static website
├── app/
│   ├── app.py             interactive dashboard (Streamlit)
│   └── theme.py           colours, chart style and page style
├── site/                  static website served by Netlify (generated)
├── outputs/               result tables and quality checks (small files read by the app)
├── data/
│   ├── reference/         hand-built tables: excise duties, provinces
│   ├── raw/               downloaded archives (not on GitHub)
│   └── clean/             cleaned Parquet files (not on GitHub)
├── docs/                  method, data notes, full results, screenshot
├── DECISIONI.md           log of every methodological choice (Italian)
└── CLAUDE.md              working rules given to the AI coding assistant
```

## How to run

Requires Python 3.12, about 3 GB of disk and 1–2 hours for the first download.

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python src/download.py          # MIMIT archives + Brent, EUR/USD, Oil Bulletin, ISTAT
python src/inspect_raw.py       # structure of every archive -> outputs/qa/inspect_raw.md
python src/clean.py             # one Parquet file per quarter in data/clean
python src/enrich.py            # provinces, daily costs and excise, station table

python src/analysis/check_sprint2.py      # averages vs MIMIT and Oil Bulletin
python src/analysis/check_sprint3.py      # net price vs industrial price
python src/analysis/rockets_feathers.py   # asymmetric error-correction models
python src/analysis/accise_passthrough.py # excise pass-through
python src/analysis/cartello.py           # dispersion around 1 August 2023

streamlit run app/app.py                  # dashboard
python src/build_site.py                  # static site in site/
```

Every script can be re-run: files that already exist are not downloaded again. The app and the site read only the small files in `outputs/`, so they run without the raw data. To view the static site locally: `cd site && python -m http.server 8000`, then open http://localhost:8000.

## How I used AI

The code was written with [Claude Code](https://claude.com/claude-code), an AI coding assistant, following the rules in [`CLAUDE.md`](CLAUDE.md): one step at a time, explain before coding, never invent data or columns. The research questions, the method choices (filters, thresholds, models, robustness checks), the validation against official figures and the interpretation of the results are mine. Every important decision is logged with its date, the alternative discarded and the reason in [`DECISIONI.md`](DECISIONI.md).

## Author

**Othman Niass** · [LinkedIn](https://www.linkedin.com/in/othman-niass) · [Live site](https://fuelpass-italia.netlify.app/)

Code released under the [MIT License](LICENSE). Data: MIMIT open data, IODL 2.0.
