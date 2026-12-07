# Decisioni di progetto

Ogni voce: data, scelta, alternativa scartata, motivo.

## Sprint 0 – Ambiente

### 2026-12-07 – Python 3.12 installato con uv
- **Scelta:** Python 3.12.16 scaricato con `uv python install 3.12`, ambiente in `.venv`.
- **Scartata:** usare Python 3.13 già presente sul Mac.
- **Motivo:** CLAUDE.md richiede 3.12; uv lo installa nella cartella utente senza toccare il Python di sistema.

### 2026-12-07 – Versioni dei pacchetti fissate
- **Scelta:** `requirements.txt` con versioni esatte (`pandas==3.1.2`, ...). Aggiunto `openpyxl` per leggere il Weekly Oil Bulletin (Excel).
- **Scartata:** nomi dei pacchetti senza versione.
- **Motivo:** chi clona il progetto ottiene lo stesso ambiente e gli stessi risultati.

## Sprint 1 – Download e struttura dei dati

### 2026-12-07 – Archivi lasciati compressi, letti direttamente dal .tar.gz
- **Scelta:** `download.py` scarica i 38 archivi (Q1 2022 – Q3 2026) e non li estrae; `clean.py` legge i CSV dentro l'archivio, un trimestre alla volta. `--extract 2022_1` estrae un trimestre solo per ispezione.
- **Scartata:** estrarre tutto in `data/raw`.
- **Motivo:** un trimestre estratto occupa ~620 MB, 19 trimestri ~12 GB; sul disco ci sono 11 GB liberi.

### 2026-12-07 – Periodo: da gennaio 2022 al 30 settembre 2026
- **Scelta:** l'analisi si ferma all'ultimo trimestre pubblicato nell'archivio MIMIT (Q3 2026).
- **Scartata:** aggiungere ottobre-dicembre 2026 dai file giornalieri correnti.
- **Motivo:** i file correnti contengono solo il giorno di oggi, non lo storico; Q4 2026 non è ancora nell'archivio.

### 2026-12-07 – Codici HTML nei testi
- **Scelta:** prima di separare i campi si decodificano solo le vere entità HTML (`&#039;`, `&#x..;`, `&amp;`, `&quot;`, `&apos;`, `&lt;`, `&gt;`, `&nbsp;`). Se il carattere decodificato è il separatore diventa uno spazio.
- **Scartata:** (a) scartare le righe con campi in più (733 righe nel solo Q1 2022); (b) decodificare tutto ciò che somiglia a `&xxx;`.
- **Motivo:** (a) perderemmo distributori validi; (b) testato: rompe 1.286 righe, perché testi come `BAR&C;` contengono un `&` seguito dal separatore vero.

### 2026-12-07 – Separatore riconosciuto file per file
- **Scelta:** il separatore è `|` se nell'intestazione ci sono più `|` che `;`, altrimenti `;`.
- **Scartata:** separatore fisso.
- **Motivo:** il MIMIT è passato da `;` a `|` il 10 febbraio 2026.

### 2026-12-07 – Intestazione sconosciuta = errore
- **Scelta:** `clean.py` traduce i nomi delle colonne con un dizionario; se trova un nome non previsto si ferma con un errore.
- **Scartata:** indovinare la colonna per posizione.
- **Motivo:** CLAUDE.md: non inventare colonne. Un cambio di formato deve essere visto, non nascosto.

### 2026-12-07 – Sigla "NA" = Napoli
- **Scelta:** tutti i CSV si leggono con `keep_default_na=False`.
- **Scartata:** impostazioni di default di pandas.
- **Motivo:** pandas trasforma la sigla di Napoli "NA" in valore mancante.

## Sprint 2 – Pulizia

### 2026-12-07 – Carburanti: solo "Benzina" e "Gasolio" con il nome semplice
- **Scelta:** si tengono solo le righe con `descCarburante` esattamente uguale a "Benzina" o "Gasolio".
- **Scartata:** includere prodotti premium di marca (Blue Diesel, Hi-Q Diesel, Blue Super, ...).
- **Motivo:** i premium hanno prezzi e qualità diversi e non sono offerti da tutti i marchi: mescolarli renderebbe i confronti tra marchi non omogenei. "Benzina" e "Gasolio" sono anche i prodotti usati dal MIMIT per i prezzi medi.

### 2026-12-07 – Filtro 1,00–3,00 euro/litro
- **Scelta:** si eliminano i prezzi fuori da 1,00–3,00 €/l; il numero di righe tolte, per trimestre e carburante, è in `outputs/qa/clean_log.csv`.
- **Scartata:** filtri statistici (es. ±3 deviazioni standard dalla media del giorno).
- **Motivo:** regola fissata in CLAUDE.md; semplice da spiegare. In Q1 2022 toglie 22.770 righe su 6,1 milioni (0,4%).

### 2026-12-07 – Duplicati
- **Scelta:** se lo stesso distributore ha più prezzi per carburante, modalità e giorno, si tiene quello con `dtComu` più recente.
- **Scartata:** media dei prezzi duplicati.
- **Motivo:** il prezzo comunicato per ultimo è quello in vigore alle 8.

### 2026-12-07 – Anomalie di formato trovate durante la pulizia
- **Scelta:** (a) l'intestazione è la prima riga che inizia con `idImpianto`; (b) `dtComu` si legge in due formati, `21/12/2022 13:30:08` e `2022-12-21 13:30:08`; (c) un giorno presente due volte nello stesso archivio (8 luglio 2022) viene trattato dalla regola sui duplicati.
- **Scartata:** (a) intestazione sempre alla riga 2; (b) un solo formato di data; (c) scartare il giorno ripetuto.
- **Motivo:** (a) il file del 30 dicembre 2024 ripete la riga "Estrazione del"; (b) con un solo formato 203.956 righe di fine 2022 risultavano illeggibili; (c) le due copie descrivono lo stesso giorno, quindi basta tenere il prezzo comunicato per ultimo.

### 2026-12-07 – Province e regioni
- **Scelta:** tabella `data/reference/province.csv` costruita dall'elenco ISTAT dei comuni (sigla → regione). Le vecchie province sarde presenti nei dati 2022 (OT, CI, VS, OG) sono aggiunte a mano con regione Sardegna. Ogni distributore riceve la provincia dell'ultima anagrafica in cui compare.
- **Scartata:** provincia diversa giorno per giorno.
- **Motivo:** la Sardegna ha cambiato province durante il periodo; con la provincia fissa ogni distributore resta nello stesso gruppo per tutta l'analisi.

### 2026-12-07 – Tipo di strada: solo autostrada / non autostrada
- **Scelta:** variabile `autostrada` = 1 se `Tipo Impianto` è "Autostradale", 0 altrimenti.
- **Scartata:** usare le categorie originali (Altro, Strada Statale, Stradale).
- **Motivo:** il 17 marzo 2022 il MIMIT ha unito "Altro" e "Strada Statale" in "Stradale": solo la distinzione autostrada / resto è confrontabile nel tempo.

## Sprint 3 – Costi e accise

### 2026-12-07 – Tabella delle accise
- **Scelta:** `data/reference/accise.csv` costruita a mano. Date di inizio e fine dagli atti normativi elencati dal Servizio Studi della Camera (temi.camera.it, tema "accise") e da Normattiva; aliquote confrontate con il foglio "Excise duties" del Weekly Oil Bulletin della Commissione UE.
- **Scartata:** usare solo il Weekly Oil Bulletin.
- **Motivo:** il Bulletin a volte data le modifiche al lunedì della settimana di pubblicazione invece che al giorno di entrata in vigore e non riporta alcune modifiche (es. dicembre 2022). La tabella viene verificata sui dati: nei giorni di cambio il prezzo medio alla pompa deve saltare di circa l'accisa × 1,22.

### 2026-12-07 – Brent e cambio nei fine settimana
- **Scelta:** nei giorni senza quotazione (fine settimana, festivi) si usa l'ultimo valore disponibile di Brent e cambio.
- **Scartata:** togliere dall'analisi i fine settimana.
- **Motivo:** i distributori cambiano prezzo anche nel fine settimana; il costo che conoscono è l'ultimo quotato.

## Controlli

### 2026-12-07 – Controllo sprint 2 senza lo storico delle medie MIMIT
- **Scelta:** (A) confronto, nello stesso giorno, tra le nostre medie regionali e il file ufficiale `MediaRegionaleStradale.csv`, ricostruite con la stessa regola MIMIT (self, fuori autostrada, prezzi comunicati negli ultimi 8 giorni); (B) confronto, su tutti i lunedì 2022-2026, tra la nostra media nazionale e il prezzo italiano del Weekly Oil Bulletin UE, che il Ministero invia ogni settimana.
- **Scartata:** cercare le medie storiche in comunicati stampa o siti terzi.
- **Motivo:** il MIMIT pubblica solo la media del giorno corrente (nessun archivio); il Bulletin è una fonte ufficiale con tutta la serie.

### 2026-12-07 – Controllo sprint 3 con il prezzo "senza tasse" del Weekly Oil Bulletin
- **Scelta:** il prezzo industriale settimanale si prende dal foglio "Prices wo taxes" del Bulletin (Italia).
- **Scartata:** il file settimanale della DGSAIE.
- **Motivo:** il vecchio sito DGSAIE (dgsaie.mise.gov.it) rimanda a un sito MASE costruito in JavaScript, da cui non è stato possibile trovare il file; il Bulletin contiene lo stesso dato.

## Analisi

### 2026-12-07 – Prezzi usati nelle medie
- **Scelta:** solo prezzi comunicati negli ultimi 8 giorni (`recente = 1`), come nelle medie ufficiali MIMIT.
- **Scartata:** tutti i prezzi presenti nel file, anche se vecchi di mesi.
- **Motivo:** un prezzo non aggiornato da mesi spesso appartiene a un impianto che non comunica più; con la regola MIMIT le nostre medie coincidono con quelle ufficiali.

### 2026-12-07 – Rockets and feathers: modello
- **Scelta:** modello a correzione d'errore asimmetrico su dati giornalieri (Borenstein, Cameron e Gilbert 1997): 14 giorni di ritardi del costo, 7 del prezzo, errori standard Newey-West (7 ritardi); variabile dipendente = prezzo netto medio del gruppo; costo = Brent in €/l. Risposte cumulate simulate per ±1 centesimo; intervalli al 95% con 500 estrazioni dei coefficienti.
- **Scartata:** (a) regressione semplice di Δprezzo su Δcosto+ e Δcosto−; (b) dati settimanali.
- **Motivo:** (a) senza correzione d'errore il modello ignora che il prezzo torna verso il legame di lungo periodo; (b) con dati settimanali si perde proprio la velocità di aggiustamento, che si misura in giorni.

### 2026-12-07 – Rockets and feathers: gruppi
- **Scelta:** stima nazionale per self e servito; per marchio, tipo di strada e provincia solo self. Marchi: gli 8 con più distributori, più "Pompe Bianche", più "Altri marchi". Un gruppo-giorno entra solo con almeno 5 prezzi.
- **Scartata:** un modello per ogni marchio esistente.
- **Motivo:** molti marchi hanno pochi impianti e stime troppo rumorose; il self è la modalità più diffusa e quella delle medie ufficiali.

### 2026-12-07 – Accise: misura del passaggio alla pompa
- **Scelta:** per ogni cambio di aliquota, stessi distributori dal giorno prima fino a 14 giorni dopo; passaggio = Δprezzo / (Δaccisa × 1,22). Quando l'accisa cambia per un solo carburante (o in modo diverso), stima differenza-nelle-differenze con l'altro carburante come controllo.
- **Scartata:** confrontare le medie nazionali prima/dopo senza tenere fissi i distributori.
- **Motivo:** tenere fissi i distributori evita che entrate e uscite dal campione spostino la media; il controllo con l'altro carburante toglie l'effetto del petrolio negli stessi giorni.

### 2026-12-07 – Cartello del prezzo medio: misura e modello
- **Scelta:** dispersione dentro ogni provincia (deviazione standard, coefficiente di variazione, differenza tra 90° e 10° percentile) dei prezzi self fuori autostrada; serie storica interrotta sul 1° agosto 2023 con trend, Brent e volatilità del Brent (finestra 6 mesi, controllo 12 mesi); panel di province con effetti fissi (linearmodels).
- **Scartata:** differenza-nelle-differenze con un gruppo di controllo.
- **Motivo:** l'obbligo vale per tutti i distributori italiani, anche in autostrada (con la media nazionale): non esiste un gruppo non trattato. Il risultato descrive cosa è cambiato intorno alla data, non un effetto causale.

## Decisioni prese durante l'analisi

### 2026-12-07 – Righe dell'anagrafica con il separatore dentro il testo
- **Scelta:** riparare le righe con campi in più. Il codice è il primo campo, comune, provincia e coordinate sono gli ultimi quattro, il tipo di impianto si riconosce dal valore e il marchio è il campo prima del tipo. 18.563 righe riparate, contate nel log.
- **Scartata:** scartare queste righe.
- **Motivo:** nel 2026 sono circa 100 impianti al giorno, quasi tutti "Pompe Bianche". Scartarli toglierebbe proprio un gruppo da confrontare con i marchi.

### 2026-12-07 – Allineamento con il Weekly Oil Bulletin: media di 7 giorni
- **Scelta:** il valore del Bulletin di un lunedì si confronta con la media dei 7 giorni che finiscono quel lunedì.
- **Scartata:** il solo prezzo del lunedì.
- **Motivo:** testate più finestre (lunedì, 5, 7, 14 giorni, spostate da 0 a 7 giorni). La media di 7 giorni dà l'errore medio più basso (0,66 centesimi contro 0,81) e la quota più alta di settimane entro 1 centesimo (86% contro 80%). Resta uno scarto medio di +0,47 centesimi, forse perché il Ministero pesa i prezzi per i volumi (non verificato).

### 2026-12-07 – Date della tabella accise confermate sui dati giornalieri
- **Scelta:** si tengono le date di legge (1 dicembre 2022, 26 settembre 2026) anche dove il Bulletin indica il lunedì successivo.
- **Scartata:** usare le date del Bulletin.
- **Motivo:** nei dati giornalieri il prezzo alla pompa salta già il giorno della data di legge: alle 8 di mattina è passato il 31-37% della variazione, il giorno dopo il 64-74%.

### 2026-12-07 – Rockets and feathers: periodo di controllo 2023-2025
- **Scelta:** oltre al periodo intero, si stimano il modello nazionale e quelli per marchio sul solo 2023-2025.
- **Scartata:** presentare solo il periodo intero.
- **Motivo:** il 2022 (crisi energetica, gasolio all'ingrosso staccato dal greggio) e il 2026 (picco del petrolio, tagli d'emergenza) possono creare un'asimmetria "finta" se il costo è misurato con il Brent. Il controllo serve a capire se il risultato regge senza quegli anni. Esito: non regge (asimmetria non distinguibile da zero sul 2023-2025).

### 2026-12-07 – Accise: passaggio corretto per i costi
- **Scelta:** oltre al passaggio grezzo e alla differenza-nelle-differenze, una versione corretta per i costi. Il modello nazionale prevede il prezzo netto dei giorni dopo il cambio usando la storia vera fino al giorno prima e il Brent effettivo; il passaggio corretto è (Δprezzo − 1,22 × Δnetto previsto) / Δtassa.
- **Scartata:** solo il passaggio grezzo.
- **Motivo:** a marzo 2026 il Brent è salito di circa il 70% nelle stesse settimane del taglio. Il dato grezzo (circa 50%) confonde il taglio con il rincaro del petrolio. La versione corretta dipende dal modello e va letta come stima, insieme alle altre due.

## Revisione (punti 4, 5, 7 e costo dei prodotti raffinati)

### 2026-12-07 – Marchio del giorno invece del marchio finale
- **Scelta:** ogni prezzo riceve il marchio che il distributore aveva quel giorno. La tabella `data/clean/marchi_periodi.parquet` ha una riga per distributore e periodo con la stessa insegna; le colonne `valido_dal`/`valido_al` coprono tutto il tempo senza buchi (il primo periodo copre anche i giorni precedenti, ogni periodo dura fino al giorno prima del successivo). Gli 8 marchi principali si scelgono per giorni-distributore.
- **Scartata:** (a) marchio dell'ultima anagrafica (versione precedente); (b) ASOF join di DuckDB.
- **Motivo:** (a) 2.224 distributori (7%) hanno cambiato insegna nel periodo, per esempio 120 da Repsol a Tamoil, 75 da Total Erg ad Api-Ip, 67 da Esso a Shell: con il marchio finale i loro prezzi passati finivano sotto il marchio nuovo. (b) l'ASOF join ordinava 118 milioni di righe e ha esaurito lo spazio su disco con i file temporanei; il join per codice impianto con condizione sulla data dà lo stesso risultato senza ordinare.
- **Effetto:** San Marco Petroli esce dagli 8 marchi principali, entra Giap.

### 2026-12-07 – Accise: intervalli di confidenza bootstrap
- **Scelta:** intervalli al 95% per le stime nazionali con 500 estrazioni che ricampionano distributori interi (stessa estrazione per i due carburanti, così la differenza-nelle-differenze resta appaiata).
- **Scartata:** errori standard analitici riga per riga.
- **Motivo:** i prezzi dello stesso distributore nei vari giorni sono legati; ricampionare il distributore intero ne tiene conto.
- **Limite dichiarato:** il bootstrap misura solo quanto i distributori differiscono tra loro, non gli shock comuni a tutti negli stessi giorni (petrolio, notizie). Gli intervalli sono quindi troppo stretti (circa ±0,5 punti percentuali) e vanno letti come limite inferiore dell'incertezza. La previsione del modello resta fissa: l'intervallo del passaggio corretto non include l'incertezza del modello.

### 2026-12-07 – Accise: controllo dei giorni prima del cambio
- **Scelta:** per ogni evento, media del prezzo nei giorni da −7 a −2 meno il prezzo del giorno −1, in quota della variazione dell'accisa e in centesimi. Allarme se l'intervallo esclude zero E il movimento supera il 10% della variazione dell'accisa.
- **Scartata:** allarme solo con l'intervallo che esclude zero.
- **Motivo:** con 20.000 distributori quasi ogni movimento, anche di pochi decimi di centesimo, risulta "significativo"; serve una soglia di grandezza.

### 2026-12-07 – Robustezza: costo = prezzo spot del prodotto raffinato
- **Scelta:** il modello nazionale (self) viene rifatto usando come costo il prezzo spot giornaliero EIA del prodotto raffinato, da FRED: benzina convenzionale New York Harbor (DGASNYH) e gasolio ULSD New York Harbor (DDFUELNYH), in $/gallone, convertiti in €/litro (÷ EURUSD ÷ 3,78541). Periodi: intero, 2022, 2023-2025, 2026.
- **Scartata:** (a) Gulf Coast o Los Angeles; (b) prezzi Platts del Mediterraneo.
- **Motivo:** (a) New York Harbor è il mercato americano più legato all'Europa (l'Europa vi esporta benzina); (b) Platts non è gratuito. Il prezzo del prodotto include il margine di raffinazione, che il Brent non vede: se l'asimmetria del 2022 nasceva da quel margine, con questo costo dovrebbe ridursi.
- **Limite:** New York non è il mercato che rifornisce l'Italia; anche questa è un'approssimazione.
- **Esito (2026-12-07):** con il prezzo del prodotto raffinato l'asimmetria del 2022 a 7 giorni si riduce di circa il 60% ma resta positiva: gasolio da +1,05 a +0,40 (intervallo +0,14 / +0,88), benzina da +0,71 a +0,30 (+0,03 / +0,65). Sull'intero periodo l'asimmetria del gasolio non è più distinguibile da zero; per la benzina resta piccola (+0,31). Nel 2023-2025 resta vicina a zero con entrambi i costi. Lettura: gran parte dell'asimmetria misurata con il Brent viene dai margini di raffinazione, ma non tutta.

### 2026-12-07 – Accise: risultati principali solo dagli eventi che superano il controllo pre-cambio
- **Scelta:** il controllo si applica per evento, carburante e metodo. Per il passaggio grezzo e per quello corretto conta il movimento dei prezzi nei giorni da −7 a −2; per la differenza-nelle-differenze conta il movimento della differenza tra i due carburanti. Sono risultati principali solo le righe che superano il controllo; le altre sono "da leggere con cautela". Tabella completa in `outputs/accise/sintesi.csv` (colonna `supera_controllo`).
- **Scartata:** (a) tenere tutti gli eventi come risultati principali e segnalare i problemi in nota; (b) escludere un evento intero appena un metodo fallisce.
- **Motivo:** (a) se i prezzi si muovevano già prima, il confronto prima/dopo mescola quel movimento con l'effetto dell'accisa. Il metodo corretto non risolve il problema, perché la sua previsione parte dal giorno 0. (b) Su alcuni eventi i metodi sbagliano per ragioni diverse: per esempio il 7 giugno 2026 i prezzi del gasolio si muovevano, ma la differenza con la benzina era stabile.
- **Effetto:** il "98% dopo 7 giorni" del taglio di marzo 2022 e l'89–98% del taglio di marzo 2026 passano tra i risultati da leggere con cautela. Nessuna variazione sul solo gasolio supera il controllo con tutti e tre i metodi su 7 giorni.

### 2026-12-07 – App pronta per Streamlit Community Cloud
- **Scelta:** l'app legge solo `outputs/` e `docs/metodo.md`, con percorsi costruiti dalla posizione di `app/app.py`; nessun file di `data/`. Si usa il `requirements.txt` del progetto.
- **Scartata:** un `requirements.txt` separato per la sola app (solo streamlit, pandas, plotly, pyarrow).
- **Motivo:** un solo elenco di dipendenze è più semplice da mantenere. L'installazione è più lenta ma funziona. Verificato su una copia pulita dei soli file del repository: l'app parte e apre tutte le schede e tutti gli eventi senza errori.

### 2026-12-07 – Grafica dell'app: un solo stile per tutto il sito
- **Scelta:** tema chiaro fisso (`.streamlit/config.toml`) e un file `app/theme.py` con colori, modello comune dei grafici Plotly, stile CSS e blocchi di pagina (intestazione, riquadri dei risultati, titoli di sezione). Colori con significato fisso: blu = prezzo alla pompa / metodo grezzo / dati FuelPass, arancione = prezzo netto / aumenti / metodo corretto, verde acqua = Brent / DiD, viola = asimmetria. Mappa delle province con scala divergente blu–grigio–rosso centrata sullo zero. Il selettore del carburante passa dalla barra laterale alla pagina.
- **Scartata:** (a) tema di Streamlit di base con i colori automatici di Plotly; (b) tema che segue il chiaro/scuro del sistema.
- **Motivo:** (a) con i colori automatici lo stesso concetto cambiava colore da un grafico all'altro, e la frase "linea arancione" poteva diventare falsa. (b) Un solo tema permette di controllare il contrasto una volta sola. La palette è stata verificata con un validatore per daltonismo: blu, arancione e verde acqua restano distinguibili tra loro. Arancione e verde acqua hanno poco contrasto con il bianco, quindi ogni grafico ha legenda e tabella.

### 2026-12-07 – Restyle scuro dell'app (sostituisce il tema chiaro)
- **Scelta:** tema scuro blu notte (#0B1020) con card dal bordo sottile, bagliore arancio-ambra in alto (#FF6A3D → #FFB020), font Google "Space Grotesk" per titoli e numeri e "Inter" per il testo, caricati dal `config.toml` di Streamlit. Hero con illustrazione SVG originale animata (pompa, linea-razzo che sale e linea-piuma che scende; animazione spenta per chi preferisce meno movimento), pulsanti LinkedIn e GitHub con il loro logo, selettore del carburante a pillole con icona, schede con icone Material, striscia "How it works" e footer con fonti e data di aggiornamento. Colori dei grafici sul fondo scuro: aumenti arancio #F2622E, cali azzurro #338CED, Brent verde acqua #0FA898, asimmetria viola #9887EF.
- **Scartata:** (a) restare sul tema chiaro; (b) usare direttamente #FF6A3D e colori più luminosi anche nelle linee dei grafici.
- **Motivo:** (a) richiesta di un aspetto più curato. (b) Il validatore per daltonismo segnala che sul fondo #0B1020 tinte troppo chiare escono dalla fascia di luminosità consigliata; i toni scelti passano tutti i controlli. Contrasto del testo verificato con la formula WCAG: il valore più basso è 5,4:1 (testo grigio tenue sulle card), sopra la soglia AA di 4,5:1. Contenuti, numeri e grafici restano gli stessi.

### 2026-12-07 – Card dei risultati: frase breve + dettaglio
- **Scelta:** nelle tre card il numero è più grande e sotto c'è una frase principale di massimo 12 parole (controllata dal codice), seguita dal dettaglio con i numeri in carattere più piccolo. La frase della prima card dipende dal risultato: dice che i rialzi passano più in fretta solo se l'intervallo al 95% esclude lo zero. Nell'hero l'illustrazione è più grande (fino a 620 px) e resta a destra del testo su desktop, sotto su telefono.
- **Scartata:** frase fissa uguale per benzina e gasolio (es. "l'effetto cambia segno con la finestra").
- **Motivo:** chi apre l'app legge prima la frase; deve essere vera per il carburante scelto. Per il cartello il segno cambia per la benzina (−0,26 → +0,95) ma non per il gasolio (−0,48 → −0,01), quindi la frase dice solo che la stima cambia molto con la finestra.

### 2026-12-07 – Grafici interattivi con una sola funzione (`th.chart`)
- **Scelta:** tutti i 10 grafici passano da `th.chart()` in `app/theme.py`. Zoom trascinando e con la rotella disattivati (`dragmode=False`, `scrollZoom=False`); barra dei comandi sempre visibile con solo zoom in, zoom out, reset e download PNG, senza logo Plotly. Sui grafici con le date: pulsanti 6M / 1Y / 2Y / All e un rangeslider sottile. Sui grafici a linee: etichetta unica per data o giorno ("x unified"), linea verticale che segue il cursore, valori a 2 decimali con l'unità (€/l, cents o %). Il coefficiente di variazione si legge in percentuale. Al cambio di carburante o di periodo i grafici compaiono con una breve dissolvenza (spenta per chi chiede meno movimento).
- **Scartate:** (a) la transizione animata di Plotly (`layout.transition`); (b) sfondo pieno dei grafici per avere PNG scaricati su fondo scuro.
- **Motivo:** (a) Streamlit ricrea il grafico quando cambiano i dati, quindi la transizione non partiva mai; in più faceva restare a metà larghezza i grafici con le date nelle schede non aperte. (b) Lo sfondo pieno copriva il bagliore arancio della pagina e si vedeva come un rettangolo; il PNG scaricato ha quindi lo sfondo trasparente. Prove fatte nel browser: zoom in/out/reset e periodi cambiano l'intervallo come atteso, la rotella non zooma, e su telefono un trascinamento col dito sopra un grafico fa scorrere la pagina (circa 350 px) senza cambiare l'intervallo del grafico.

### 2026-12-07 – Diesel di default; hero leggibile su telefono
- **Scelta:** l'app si apre sul gasolio. Le due linee dell'illustrazione (razzo e piuma) sono visibili per impostazione e l'animazione parte da "nascoste" (`animation-fill-mode: both`, tratteggio di 400 unità al posto di `pathLength`). Su schermi stretti il nome va su una riga e i pulsanti LinkedIn e GitHub stanno insieme sulla riga sotto.
- **Scartata:** linee nascoste per impostazione e rese visibili solo dall'animazione, con `pathLength="1"`.
- **Motivo:** il gasolio è il carburante dove i dati mostrano l'asimmetria più chiara, quindi è il risultato più interessante da vedere per primo. Su alcuni browser per telefono (Safari su iPhone in particolare) `pathLength` può essere ignorato e l'animazione non mostrare le linee: con la nuova impostazione, se l'animazione non parte, le linee restano visibili. Verificato a 375 px anche con tutte le animazioni disattivate.

### 2026-12-07 – Riepilogo delle scelte di design di oggi
- **Scelte:** tema scuro con font Space Grotesk/Inter e illustrazione SVG originale; card dei risultati con numero grande, frase di massimo 12 parole e dettaglio piccolo; grafici uniformati da `th.chart()` (niente zoom accidentale, barra minima, periodi e rangeslider sulle date); app aperta sul gasolio; linee dell'hero visibili anche senza animazione; pulsanti LinkedIn e GitHub sulla stessa riga su telefono. Nella card Rockets & feathers una riga dice come cambia l'asimmetria 2022–2026 usando il prezzo del prodotto raffinato (EIA) invece del Brent: gasolio −65% (+0,75 → +0,26), benzina quasi invariata (+0,38 → +0,31). Il testo è scritto dal codice: dice "most of it is refining margins" solo se la riduzione è almeno metà. `app.py` ricarica `theme.py` a ogni esecuzione.
- **Scartate:** la stessa frase "circa 60%, soprattutto margini di raffinazione" per entrambi i carburanti; riavviare a mano l'app su Streamlit Cloud dopo ogni modifica dello stile.
- **Motivo:** per la benzina la riduzione è solo del 19% e l'asimmetria con il prodotto raffinato resta (intervallo +0,03 / +0,58), quindi la frase sarebbe falsa; il 60% vale per il solo 2022. Streamlit Cloud rilancia `app.py` dopo un push ma tiene in memoria i moduli importati: senza il reload la versione online mostrava il vecchio stile. Correzioni collegate: in `docs/risultati.md` e nel README quattro valori erano arrotondati male (0,7047 scritto 0,71; 0,1248 scritto 0,13 due volte; 0,9049 scritto 0,91), ora 0,70 / 0,12 / 0,90.

### 2026-12-07 – Versione statica del sito per Netlify
- **Scelta:** `src/build_site.py` esegue `app/app.py` con un finto modulo `streamlit` che, invece di disegnare, scrive l'HTML, le tabelle e i dati dei grafici (JSON) per ogni combinazione dei selettori (scheda × carburante: 44 stati). Il sito in `site/` usa CSS e JavaScript propri che imitano l'aspetto di Streamlit. Plotly.js, i font (Inter, Space Grotesk, icone Material) e la mappa del mondo sono copiati dentro `site/`. Quando si cambia carburante, il selettore della variazione d'accisa torna al valore iniziale, come fa Streamlit quando cambiano le opzioni. Corretto anche il grafico "By group": più spazio in alto perché, su telefono, il titolo dell'asse si sovrapponeva alla barra degli strumenti (vale sia per l'app sia per il sito).
- **Scartate:** riscrivere i calcoli in JavaScript; caricare Plotly e i font da un CDN.
- **Motivo:** riusando `app.py` i numeri del sito sono quelli dell'app per costruzione, e una modifica all'app si riporta sul sito rilanciando lo script. Controllo fatto: tutte le 1.520 celle delle tabelle sono uguali a quelle dell'app (AppTest), così come il testo visibile e i dati dei 43 grafici confrontati nel browser. Con i file in locale il sito funziona anche se un CDN cambia o è irraggiungibile, e non fa nessuna richiesta a server esterni.

### 2026-12-07 – Licenza e pagina GitHub
- **Scelta:** licenza MIT per il codice; i dati restano sotto la licenza del fornitore (MIMIT: IODL 2.0, che chiede di citare la fonte), con una nota nel README. Il README è riorganizzato per chi arriva da LinkedIn: sito Netlify come link principale, Streamlit come alternativa, risultati chiave in una tabella, una sezione onesta sull'uso dell'AI.
- **Scartate:** nessuna licenza (il codice non sarebbe riutilizzabile da nessuno); una licenza unica per codice e dati.
- **Motivo:** la MIT è la più semplice e diffusa per un progetto portfolio. I dati non sono miei: la licenza IODL 2.0 è indicata sulla pagina del dataset MIMIT, quindi non posso rilicenziarli.
