# FuelPass – istruzioni per Claude Code

## Chi sono e come lavoriamo
- Sono uno studente di economia (MSc International Business and Entrepreneurship, Digital Management, Università di Pavia). Ho poca esperienza di programmazione.
- Questo progetto va nel mio portfolio per candidarmi a stage in big tech. Devo saper spiegare ogni riga a un colloquio.
- Parlami sempre in italiano. Codice, commenti nel codice e messaggi di commit in inglese.
- Lavora UN passaggio alla volta. Prima di scrivere codice, spiegami in 3-5 righe cosa farai e perché, poi aspetta il mio ok se il passaggio cambia la struttura del progetto.
- Dopo ogni script: dimmi come lanciarlo, cosa deve uscire e quale controllo fare per capire se il risultato è giusto.
- Non inventare dati, colonne o URL. Se non sei sicuro della struttura di un file, aprilo e guardalo prima.
- Ogni scelta importante (filtri, soglie, metodi) va scritta in DECISIONI.md con data, scelta, alternativa scartata e motivo.

## Il progetto
Misuriamo quanto velocemente i prezzi di benzina e gasolio in Italia seguono aumenti e cali dei costi ("rockets and feathers"), per marchio, provincia e tipo di strada. Misuriamo anche quanta parte dei tagli delle accise del 2026 è arrivata alla pompa. Estensione: effetto del cartello del prezzo medio (dal 1 agosto 2023) sulla dispersione dei prezzi.

## Dati
- MIMIT, archivio prezzi carburanti (open data): file trimestrali .tar.gz dal 2015, due per trimestre: "Anagrafica impianti attivi" e "Prezzo alle 8 di mattina". Pagina: https://www.mimit.gov.it/index.php/it/open-data/elenco-dataset/carburanti-archivio-prezzi
- MIMIT, dati giornalieri correnti (prezzi + anagrafica): https://www.mimit.gov.it/it/open-data/elenco-dataset/carburanti-prezzi-praticati-e-anagrafica-degli-impianti
- ATTENZIONE: separatore, nomi delle colonne e formato date possono cambiare tra anni. Controlla ogni file e normalizza i nomi in uno schema unico.
- Brent giornaliero (FRED, serie DCOILBRENTEU) e cambio EUR/USD (BCE).
- Accise: tabella costruita a mano in data/reference/accise.csv (data_inizio, data_fine, carburante, aliquota_eur_1000l, fonte).
- Periodo di lavoro: da gennaio 2022 a oggi.

## Regole tecniche
- Python 3.12, ambiente virtuale in .venv, dipendenze in requirements.txt.
- DuckDB + Parquet per i dati grandi. Lavora un trimestre alla volta, mai tutto in memoria.
- Struttura: src/ (download.py, clean.py, enrich.py, analysis/), app/ (Streamlit), outputs/, data/raw, data/clean, data/reference.
- data/raw e data/clean NON vanno su GitHub (.gitignore). data/reference sì.
- Script rilanciabili da zero: se un file esiste già, non riscaricarlo.
- Prezzo netto = prezzo / 1.22 - accisa del giorno (in euro al litro). Costo Brent in euro al litro = Brent USD/barile / EURUSD / 158.987.
- Filtri di base: tieni benzina e gasolio; self e servito separati; escludi prezzi fuori da 1.00–3.00 euro/litro e documenta quante righe togli.

## Controlli obbligatori
- Sprint 1: numero di distributori attivi intorno a 20 mila.
- Sprint 2: media nazionale giornaliera self entro 1 centesimo dalla media pubblicata dal MIMIT su alcune date campione.
- Sprint 3: prezzo netto coerente con il prezzo industriale settimanale MIMIT.

## Linguaggio dei risultati
Un'asimmetria non prova un cartello. Nei testi scrivi "i dati mostrano", elenca le cause alternative (scorte, concorrenza locale, costi) e non accusare singoli distributori o marchi.
