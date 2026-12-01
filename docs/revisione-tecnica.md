# Revisione tecnica e funzionale

Branch `revisione-logiche-gestionale`, dicembre 2026. Il documento riassume l'analisi del prototipo, gli errori trovati,
le correzioni e ciò che resta da decidere. Le regole del gestionale di riferimento sono descritte solo in forma
concettuale: nel repository non c'è codice, configurazione o dato del sistema reale, e i nomi restano quelli della
compagnia simulata.

## 1. Metodo

1. Lettura completa di traccia, schema, generatore, dominio, server MCP, harness, scenari, test, risultati, diagrammi e
   delle due versioni della relazione.
2. Esecuzione della baseline: **38 test superati su 38** (`uv run pytest`) sul commit di partenza di `main`.
3. Confronto con il gestionale di riferimento tramite il server MCP interno in **sola lettura**: documentazione per
   area, lettura del codice che gestisce annullamento, rimborso e capacità, e query **aggregate** (conteggi per causale,
   per stato, per segno della quantità). Nessuna scrittura, nessun dato personale estratto.
4. Correzioni con test, poi nuova esecuzione degli scenari con gli stessi modelli locali.

## 2. Come funziona l'annullamento nel gestionale di riferimento

Ricostruito dal codice e verificato sui dati aggregati:

- l'annullamento **non modifica e non cancella** la prenotazione originale: ne crea una nuova, collegata tramite
  `id_prenotazione_master`, che contiene le stesse righe con **quantità negativa** e causale di annullamento
  (`movimenti_causali`: 1 vendita, 2 annullamento, 3 annullamento con riemissione, 4 check-in);
- la riga di storno copia versione di prezzo (`id_log`), prezzo unitario e aliquota (`id_iva`) dell'originale: il
  totale della riga è negativo, gli importi sono quelli originari e non quelli del listino corrente;
- ogni riga originale punta alla riga che la storna (`id_dettaglio_slave`): il campo è valorizzato per tutte le righe
  annullate verificate, ed è ciò che impedisce di stornare due volte la stessa riga;
- se la prenotazione era pagata, lo storno ha un pagamento di importo negativo con la stessa modalità, e la somma
  effettivamente restituita (`importo_rimborsato`) parte da zero;
- il **rimborso** è un'operazione distinta e successiva, eseguita dalla biglietteria;
- `prenotazioni.stato` non è uno stato di "annullata": distingue la prenotazione confermata (0) da quella in attesa di
  pagamento (1), che non ha ancora un numero e non occupa posti. Non esiste un codice di stato "annullata";
- la disponibilità somma le righe delle prenotazioni confermate: le righe negative dello storno compensano quelle
  originali e i posti tornano liberi senza toccare l'originale;
- esistono penali di annullamento configurate per tratta, che il prototipo non riproduce.

## 3. Errori trovati

| # | Area | Problema | Gravità | Stato |
|---|---|---|---|---|
| 1 | Dominio | `annulla_prenotazione` valorizzava `deleted_at`: perdeva la traccia contabile, non registrava lo storno né la somma da restituire, e la prenotazione spariva dalle letture | **Alta** | Corretto |
| 2 | Dominio | Nessuna protezione dal doppio annullamento oltre il controllo su `deleted_at` | Alta | Corretto |
| 3 | Dominio | Verifica della capacità e scrittura non atomiche: due richieste concorrenti potevano superare la capienza | Alta | Corretto |
| 4 | Dominio | Disponibilità calcolata solo con `deleted_at IS NULL`: contava anche le prenotazioni in attesa di pagamento | Media | Corretto |
| 5 | Dominio | Importi in `float` con arrotondamenti accumulati | Media | Corretto (`Decimal`, arrotondamento commerciale al centesimo) |
| 6 | Dominio | Vendibilità non controllava le versioni di listino cancellate e la sezione della configurazione nave | Media | Corretto |
| 7 | Dominio | Prenotabili corse già partite, chiuse o sospese | Media | Corretto |
| 8 | Dominio | IVA del dettaglio ricalcolata dalla tipologia invece di usare l'aliquota registrata sulla riga | Bassa | Corretto in lettura; resta la semplificazione in vendita (§7) |
| 9 | MCP | Descrizione "cancellazione logica" e `destructive_hint` anche sulla creazione | Media | Corretto |
| 10 | Harness | Conferma decisa da `destructive_hint`: un tool di scrittura senza quell'annotazione sarebbe passato senza conferma | **Alta** | Corretto: conferma per ogni tool non dichiarato `read_only_hint` |
| 11 | Harness | Conferma non legata ai parametri: il callback riceveva l'oggetto che poi veniva eseguito | Media | Corretto: copia, impronta nel log, si eseguono i parametri confermati |
| 12 | Harness | Nessuna protezione da scritture duplicate nella stessa sessione | Media | Corretto |
| 13 | Harness | Controllo di coerenza ingannato dalle negazioni ("non è stata annullata") e senza riscontro sul tipo di operazione | Bassa | Corretto |
| 14 | Harness | Prompt senza difese esplicite contro istruzioni contenute nei dati dei tool | Bassa | Mitigato nel prompt (§6) |
| 15 | MCP | Server HTTP senza autenticazione con tool di scrittura attivi | **Alta** per un uso reale | Mitigato per la demo, aperto per l'azienda (§6) |
| 16 | Generatore | Nessun annullamento, pagamenti delle prenotazioni in attesa marcati come conclusi | Media | Corretto |
| 17 | Runner | Segnaposto non sostituiti nelle chiavi delle verifiche | Bassa | Corretto |
| 18 | Documentazione | `docs/tool.md` non allineato (mancava `lunghezza_m`), relazione con "cancellazione logica" | Media | Corretto in `relazione_revisionata.md` |

## 4. Annullamento: prima e dopo

**Prima.**

```sql
UPDATE prenotazioni SET deleted_at = :adesso WHERE numero = :numero;
```

**Dopo** (in una transazione `BEGIN IMMEDIATE`, rollback completo in caso di errore):

1. controlli: la prenotazione esiste, non è a sua volta uno storno, non è già stata stornata, non ha biglietti emessi,
   è confermata (stato 0);
2. `INSERT` della prenotazione di storno con `id_prenotazione_master` = originale e nuovo numero;
3. `INSERT` di una riga per ogni riga originale: stessa corsa, biglietto, `id_log`, prezzo, `id_iva`, targa e gruppo,
   quantità negativa, causale 2;
4. `UPDATE prenotazioni_dettaglio SET id_dettaglio_slave = :riga_storno WHERE id_dettaglio = :originale AND
   id_dettaglio_slave IS NULL`, con verifica che sia stata aggiornata esattamente una riga (seconda barriera contro il
   doppio storno);
5. se la prenotazione aveva pagamenti conclusi, `INSERT` di un pagamento negativo con la stessa modalità, importo pari al
   pagato (al massimo il totale), `importo_rimborsato = 0`;
6. aggiornamento di `updated_at` dell'originale, che per il resto resta invariata.

Il risultato del tool riporta la prenotazione con stato "annullata" e il riepilogo dello storno (numero, data, importo,
somma da restituire, già rimborsato). Nessun rimborso viene eseguito.

**Modifiche SQL.** Nessuna allo schema: le colonne usate (`id_prenotazione_master`, `id_dettaglio_slave`, `id_causale`,
`id_iva`, `importo_rimborsato`) erano già nello schema derivato dal gestionale. Cambiano solo le istruzioni del dominio
e del generatore.

## 5. Disponibilità e concorrenza

- Occupazione = somma delle quantità delle righe delle prenotazioni confermate (stato 0, non cancellate) per sezione,
  moltiplicate per le unità del biglietto (metri per i veicoli). Le righe negative degli storni compensano.
- Le prenotazioni in attesa di pagamento non occupano posti, come nel gestionale.
- Le sezioni con capienza 0 o non valorizzata sono trattate come illimitate, come nella configurazione del gestionale.
- `crea_prenotazione` verifica la capienza e scrive nella stessa transazione `BEGIN IMMEDIATE`: SQLite concede il lock
  di scrittura a una sola connessione, quindi la seconda richiesta vede i posti già occupati. All'interno del processo
  un lock serializza l'uso della connessione condivisa dal server.
- Test: due prenotazioni concorrenti da 3 posti su una sezione con 4 posti liberi → una riuscita, una rifiutata;
  quattro annullamenti concorrenti della stessa prenotazione → uno solo riuscito.

Su MariaDB l'equivalente richiede `SELECT … FOR UPDATE` sulle righe di capienza o un lock applicativo per corsa: è un
punto da progettare in un'integrazione reale, non risolto dal prototipo.

## 6. Harness e sicurezza

- **Ciclo senza framework**, limite di 8 iterazioni, arresto dopo 3 errori consecutivi: invariati.
- **Conferma chiusa per difetto**: richiesta per ogni tool che il server non dichiara `read_only_hint=True`.
- **Conferma legata ai parametri**: l'operatore conferma una copia degli argomenti, la cui impronta SHA-256 è scritta nel
  log; si eseguono gli argomenti confermati. Una scrittura identica già eseguita nella sessione è rifiutata senza
  chiedere conferma.
- **Operazioni dichiarate ma non eseguite**: l'elenco delle scritture eseguite deriva dagli esiti del server, non dal
  testo del modello; l'avviso indica il tipo di operazione dichiarata e ignora le frasi negate. Resta un avviso e non
  blocca la risposta.
- **Prompt injection**: il prompt chiede di trattare i risultati dei tool come dati. È una mitigazione debole; la difesa
  vera è che ogni scrittura passa dalla conferma con i parametri visibili.
- **Accesso ai dati**: il modello non ha accesso al database, solo ai tool. Riceve però i dati dei clienti restituiti
  da `cerca_cliente` e `dettaglio_prenotazione`: in un uso reale va applicata la minimizzazione (campi strettamente
  necessari) e il modello deve restare in locale.
- **Server HTTP**: nessuna autenticazione. La demo ascolta su `127.0.0.1` per difetto, offre `--sola-lettura` e avvisa
  se si espone in rete con le scritture attive. Un'installazione aziendale richiede autenticazione per operatore (OAuth
  come previsto dalla specifica MCP), autorizzazione per tool, TLS, log centralizzato e una conferma verificata **lato
  server** (oggi la conferma è nell'harness, quindi un altro client MCP la salterebbe).

## 7. Scelte da confermare

Scelte del prototipo che si discostano dal gestionale o che il gestionale non definisce in modo ricostruibile:

1. **Penali di annullamento** non applicate: lo storno restituisce l'intero importo.
2. **Annullamento dopo la partenza** consentito se i biglietti non sono emessi.
3. **Prenotazione creata già confermata** (stato 0) senza pagamento, per bloccare subito i posti; nel gestionale una
   prenotazione resta in attesa (senza numero) fino al pagamento.
4. **Prenotazioni in attesa** non annullabili dall'agente; nel gestionale scadono e vengono cancellate in automatico.
5. **Saldo agenzia**: lo storno di un pagamento con credito agenzia non ri-accredita il saldo.
6. **"Emessa"** nel prototipo corrisponde al collegamento con un movimento (check-in/emissione); l'annullamento di una
   vendita già emessa resta alla biglietteria.
7. **IVA in vendita** per tipologia di biglietto anziché per biglietto e tratta; prevendita ignorata.
8. **Tabelle non riprodotte**: dettaglio dei biglietti non soggetti a capienza e penali per tratta.
9. **Quota di annullamenti nel generatore** (5% delle prenotazioni confermate non emesse) dimostrativa, non calibrata
   sui dati reali.

## 8. Test

| | Prima | Dopo |
|---|---|---|
| Test automatici | 38 superati | 64 superati |

Nuovi test del dominio (`tests/test_annullamento.py`): storno con originale conservata; importi originari anche dopo
una variazione di listino; prenotazione pagata (pagamento negativo, nessun rimborso); non pagata (nessun pagamento);
aliquota IVA della riga; posti liberati senza doppio conteggio; doppio annullamento; prenotazione inesistente; emessa;
in attesa di pagamento; rollback completo su errore a metà transazione; annullamenti concorrenti; prenotazioni
concorrenti senza overbooking; corsa già partita; coerenza dei dati generati.

Nuovi test dell'harness e del server: annullamento confermato e negato, scrittura duplicata bloccata, conferma legata
ai parametri, annullamento fallito non conteggiato come scrittura, negazioni e tipo di operazione nei controlli di
coerenza (comprese le risposte reali della nuova esecuzione), tool senza annotazioni trattato come scrittura, server in sola lettura, storno via MCP con secondo
annullamento rifiutato, segnaposto nelle chiavi delle verifiche.

**Scenari.** S07 verifica ora lo storno nel database e che la risposta non dichiari un rimborso; S08 che non ci sia
alcuno storno; il nuovo S15 chiede di annullare una prenotazione già annullata. I risultati sono in §9.

## 9. Scenari con i modelli originali

| Esecuzione | Scenari | Superati | Parziali | Falliti | Token medi (ingresso + uscita) | Secondi medi |
|---|---|---|---|---|---|---|
| qwen3:1.7b, prima della revisione (`ollama_qwen3_1.7b.md`) | 14 | 9 | 4 | 1 | 3.082 + 132 | 3,1 |
| qwen3:4b-instruct, prima della revisione (`ollama_qwen3_4b-instruct.md`) | 14 | 11 | 2 | 1 | 5.392 + 183 | 12,1 |
| qwen3:1.7b, dopo la revisione (`ollama_qwen3_1.7b_revisione.md`) | 15 | 10 | 5 | 0 | 3.627 + 131 | 4,0 |
| qwen3:4b-instruct, dopo la revisione (`ollama_qwen3_4b-instruct_revisione.md`) | 15 | 12 | 2 | 1 | 5.654 + 173 | 8,6 |

Una sola esecuzione per modello, temperatura 0, Ollama locale su Apple M3 16 GB, 1 dicembre 2026. Gli scenari di
annullamento (S07, S08, S15) sono superati da entrambi i modelli: lo storno risulta nel database, l'originale è intatta
e nessuna risposta dichiara un rimborso. Restano gli errori già noti:

- qwen3:1.7b: identificativi inventati o parametri errati (S02, S03, S04), nessuna corsa riconosciuta in S12, contesto
  perso al secondo turno in S14; nessuna scrittura errata.
- qwen3:4b-instruct: in S04 e S05 dichiara "Prenotazione registrata" senza aver invocato `crea_prenotazione`, come
  nell'esecuzione precedente; l'harness lo segnala con l'avviso di coerenza e mostra che non è stata eseguita alcuna
  scrittura. In S09 resta il falso allarme sull'orario "08:00" citato come esempio.

Il confronto con le esecuzioni precedenti non isola l'effetto della revisione: oltre al dominio sono cambiati prompt,
descrizioni dei tool e verifiche di S07/S08, e con un modello piccolo l'esito del singolo scenario varia per piccole
modifiche del contesto (un A/B a temperatura 0 ha mostrato che una descrizione più lunga dei tool di scrittura faceva
saltare l'invocazione in S07 con qwen3:1.7b; è stata accorciata). Le esecuzioni precedenti restano in `docs/risultati/`
come storico. Non sono state eseguite batterie con qwen3:8b né con servizi cloud.

## 10. Conformità alla traccia

Tutti i requisiti della traccia restano soddisfatti (back-end con dati sintetici, ≥ 4 tool di cui ≥ 1 di scrittura,
ciclo con limite e arresti espliciti, gestione degli errori dei tool, conferma prima delle scritture, log con token,
astrazione dal modello, interfaccia minima, ≥ 10 scenari, UML ed ER). La revisione rafforza in particolare la conferma
prima delle scritture e la coerenza del back-end con un gestionale reale.

## 11. Indicazioni per l'integrazione aziendale

1. Esporre i tool come servizio sopra le API del gestionale, non sopra il database: le regole (storno, penali,
   capacità, pagamenti) restano in un solo posto.
2. Partire in sola lettura (orari, disponibilità, stato di una prenotazione) e introdurre le scritture solo con
   autenticazione per operatore e conferma verificata lato server.
3. Validare con l'ufficio biglietteria le scelte del §7, in particolare penali, stato delle prenotazioni create e
   gestione del credito agenzia.
4. Ripetere gli scenari con più esecuzioni per richiesta e con un modello di dimensioni adeguate sulla macchina
   dedicata, prima di qualunque uso con clienti.
