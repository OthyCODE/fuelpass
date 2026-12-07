# MIMIT raw data – Q1 2022 inspection

Written in sprint 1 (2026-12-07). Source page:
https://www.mimit.gov.it/index.php/it/open-data/elenco-dataset/carburanti-archivio-prezzi

## Available quarters

The archive page lists 47 quarters, from **Q1 2015 to Q3 2026** (Q4 2026 not published yet).
Each quarter has two `.tar.gz` files with this URL pattern:

```
https://opendatacarburanti.mise.gov.it/categorized/prezzo_alle_8/{YYYY}/{YYYY}_{Q}_tr.tar.gz
https://opendatacarburanti.mise.gov.it/categorized/anagrafica_impianti_attivi/{YYYY}/{YYYY}_{Q}_tr.tar.gz
```

The page also links a metadata PDF:
https://www.mimit.gov.it/images/stories/opendata/Metadati_10_febbraio_2026_prezzi_carburanti_archivio.pdf (not read yet).

## Files in Q1 2022

Downloaded by `src/download.py` into `data/raw/prezzi/2022_1_tr/` and `data/raw/anagrafica/2022_1_tr/`.

| | Prices | Station registry |
|---|---|---|
| Archive size | 56.0 MB | 104.6 MB |
| Files | 88 daily CSVs | 88 daily CSVs |
| File name | `prezzo_alle_8-YYYYMMDD.csv` | `anagrafica_impianti_attivi-YYYYMMDD.csv` |
| Encoding | ASCII | UTF-8 |
| Separator | `;` | `;` |
| Decimal mark | `.` | `.` |
| Line 1 | `Estrazione del YYYY-MM-DD` (not the header: skip it) | same |
| Line 2 | column names | column names |
| Data rows (all 88 files) | 8,241,566 | 1,944,964 |
| Rows per file | 87,889 – 95,141 | 20,453 – 22,442 |
| Unique `idImpianto`, whole quarter | 23,298 | 23,303 |
| Unique `idImpianto` per day | 20,433 – 22,432 (mean 22,093) | 20,453 – 22,442 (mean 22,102) |

**Missing days:** 15 and 16 March 2022 are missing in both datasets (88 files instead of 90).

**Sprint 1 check (about 20 thousand active stations):** passed, with about 22,100 stations per day.

Column names are identical in all 88 files of each dataset.

## Prices: `prezzo_alle_8`

Columns: `idImpianto;descCarburante;prezzo;isSelf;dtComu`

| Column | Meaning | Notes |
|---|---|---|
| idImpianto | station id | join key with the registry |
| descCarburante | fuel name | free text, many brand names (see below) |
| prezzo | price, €/litre (€/kg for methane) | dot decimal |
| isSelf | 1 = self service, 0 = served | |
| dtComu | when the station last communicated this price | `DD/MM/YYYY HH:MM:SS`; can be days or months older than the file date |

First 5 rows of `prezzo_alle_8-20220101.csv`:

```
idImpianto;descCarburante;prezzo;isSelf;dtComu
6492;Hi-Q Diesel;1.644;1;31/12/2021 01:41:26
6612;Hi-Q Diesel;1.669;1;31/12/2021 01:43:21
6484;Hi-Q Diesel;1.674;1;31/12/2021 01:41:18
6503;Hi-Q Diesel;1.676;1;31/12/2021 01:41:48
6632;Hi-Q Diesel;1.669;1;31/12/2021 01:43:34
```

Most frequent `descCarburante` values (rows in the quarter): Benzina 3,065,648; Gasolio 3,052,392;
Blue Diesel 537,689; GPL 399,933; Blue Super 260,378; Hi-Q Diesel 175,861; Metano 131,337;
Gasolio Premium 115,368; Supreme Diesel 92,227; HiQ Perform+ 84,734; and more.

`isSelf`: 4,449,234 rows self (1), 3,792,332 rows served (0).

Price range: 0.001 to 1974 €. Rows outside 1.00–3.00 €: 433,974, mostly GPL (397,221).
For Benzina it is 10,837 rows and for Gasolio 11,932.

## Station registry: `anagrafica_impianti_attivi`

Columns: `idImpianto;Gestore;Bandiera;Tipo Impianto;Nome Impianto;Indirizzo;Comune;Provincia;Latitudine;Longitudine`
(some names contain spaces).

First 5 rows of `anagrafica_impianti_attivi-20220101.csv`:

```
idImpianto;Gestore;Bandiera;Tipo Impianto;Nome Impianto;Indirizzo;Comune;Provincia;Latitudine;Longitudine
46351;DI BENEDETTO CARBURANTI S.R.L.;DBCarburanti;Altro; VILLASETA;VILLASETA S.S.115 KM 186,225  ;AGRIGENTO;AG;37.29331979071349;13.569776862859726
23778;ALFONSO DI BENEDETTO CARBURANTI LUBRIFICANTI SRL;Sicilpetroli;Altro;A. Di Benedetto srl Via Imera Ag;VIA IMERA 10 92100;AGRIGENTO;AG;37.312390927445705;13.58591309570079
49195;EOS SERVICES S.R.L. A SOCIO UNICO;Q8;Altro;AG021;VIA PETRARCA S.N. 92100;AGRIGENTO;AG;37.29823424642592;13.589792251586909
49460;EOS SERVICES S.R.L. A SOCIO UNICO;Q8;Altro;AG023;CONTRADA FONTANELLE S.N. 92100;AGRIGENTO;AG;37.32612049037331;13.591820001602168
49459;EOS SERVICES S.R.L. A SOCIO UNICO;Q8;Altro;AG024;VILLAGGIO MOSE' S.N.C. 92100;AGRIGENTO;AG;37.274323998719915;13.61422437766179
```

## Problems found (to handle in cleaning)

1. **Broken rows from 17 March 2022.** 733 registry rows in 15 files have 11 or 12 fields instead of 10.
   Cause: apostrophes written as the HTML code `&#039;`, whose `;` is read as a separator
   (e.g. `CANICATTI&#039; (AG)`). Fix: replace `&#039;` with `'` before parsing.
2. **`Tipo Impianto` categories change on 17 March 2022.** Until 16 March: `Altro`, `Strada Statale`,
   `Autostradale`. From 17 March: `Stradale`, `Autostradale`. Only motorway vs non-motorway
   is comparable across the change.
3. **Missing days:** 15–16 March 2022.
4. **Stale prices:** `dtComu` on 1 January 2022 goes back to 1 January 2021, so some prices were not updated for months.
5. **24 station ids** appear in the price file but not in the same day's registry.
6. **Fuel names are free text** (brand products such as "Blue Diesel", "Hi-Q Diesel"). We must decide
   whether "Benzina" and "Gasolio" mean only the plain names or also the premium products.

## All quarters, Q1 2022 – Q3 2026

Checked with `src/inspect_raw.py` (full report: `outputs/qa/inspect_raw.md`) and `src/clean.py` (row counts: `outputs/qa/clean_log.csv`).

| | Prices | Station registry |
|---|---|---|
| Archives | 19 | 19 |
| Raw data rows | 160,677,787 (all fuels) | 40,122,858 |
| Rows kept | 118,556,634 (Benzina and Gasolio) | 40,100,983 (after removing duplicates) |
| Separator | `;` until 2025, `\|` in 2026 | same |
| Column names | identical in every file | identical in every file |

Missing days (both datasets): 2022-03-15, 2022-03-16, 2025-01-11, 2026-09-05.

Anomalies, and how `clean.py` handles them:

1. **Same day twice**: `prezzo_alle_8-20220708.csv` appears twice in the Q3 2022 archive (69,361 duplicate price rows; 21,875 registry rows). For each station, fuel and mode, the latest communication is kept.
2. **Header not on line 2**: on 2024-12-30 (prices) and 2024-09-11 (registry) the "Estrazione del" line is repeated. The header is found as the first line starting with `idImpianto`.
3. **Two date formats for `dtComu`**: `21/12/2022 13:30:08` and, in some files from late December 2022, `2022-12-21 13:30:08`. Reading only the first format would make 203,956 rows unreadable.
4. **Separator inside text fields (registry)**: from 2023 a few station addresses or operator names contain `;`. In 2026 many names contain ` | gestori.prezzibenzina.it`, about 100 stations a day, mostly independent ("Pompe Bianche") stations. These 18,563 rows are repaired, not dropped. The id is the first field, the last four are municipality, province and coordinates, and the station type has few possible values.
5. **Prices below 1 euro in Q1 2022**: about 300 a day, probably wrong or very old values, gone after March 2022. They are removed by the 1.00–3.00 filter: 31,186 out-of-range rows over the whole period, of which 22,770 in Q1 2022.
6. **HTML entities** (`&#039;`) everywhere in the registry from March 2022: decoded before splitting fields.
