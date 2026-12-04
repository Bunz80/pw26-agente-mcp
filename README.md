# PW 26 — Agente AI per il back-office prenotazioni traghetti

Project Work L-31 (Università Pegaso), Tema 1 – Traccia PW 26:
*Integrazione di AI agent nel sistema informativo di un'impresa: server MCP e harness agentico.*

Impresa simulata: **Golfo Linee Marittime** (compagnia di traghetti fittizia, golfo di Napoli).
Tutti i dati sono **sintetici**: nessun dato personale reale né aziendale riservato.

## Architettura

| Componente | Cartella | Ruolo |
|---|---|---|
| Back-end | `src/pw26/backend` | Base dati relazionale SQLite + generatore di dati sintetici |
| Server MCP | `src/pw26/mcp_server` | Espone le funzionalità come tool MCP (≥4, almeno 1 di scrittura) |
| Harness | `src/pw26/harness` | Ciclo agentico scritto a mano, HITL, log JSON, astrazione del modello |
| Scenari | `scenari/` | ≥10 scenari di test (normali e anomali) |
| Documentazione | `docs/` | Diagrammi UML/ER, documentazione tool, rapporto |

## Piano di lavoro

Ogni milestone è verificabile (test o artefatto).

| # | Milestone |
|---|---|
| M0 | Repository, struttura, piano |
| M1 | Schema ER + base dati + dati sintetici |
| M2 | Server MCP: 9 tool con schema I/O + test |
| M3 | Astrazione provider (Ollama + cloud free tier) |
| M4 | Ciclo agentico: max iterazioni, stop, errori, HITL |
| M5 | Log strutturato JSONL con token + CLI |
| M6 | 10+ scenari eseguiti, log e screenshot |
| M7 | Diagrammi UML (casi d'uso, classi, sequenza) + ER |
| M8 | Rapporto: contesto, design, snippet, analisi costi/benefici |
| M9 | Consegna per pre-valutazione |
| — | Revisioni dopo il feedback (entro 01/02) |

## Installazione

```bash
uv sync
uv run python -m pw26.backend.genera          # crea data/golfo.db (≈6.000 prenotazioni sintetiche)
uv run pytest -q                              # test
```

### Server MCP

```bash
uv run python -m pw26.mcp_server.server                          # stdio (per client MCP locali)
uv run python -m pw26.mcp_server.server --http --porta 8765      # HTTP su http://127.0.0.1:8765/mcp
uv run python -m pw26.mcp_server.server --http --host 0.0.0.0 --sola-lettura   # server dimostrativo in rete (solo DB sintetico!)
uv run python -m pw26.mcp_server.documenta                       # rigenera docs/tool.md dagli schemi reali
```

9 tool (6 di lettura, 3 di scrittura eseguiti solo dopo la conferma dell'operatore): vedi [`docs/tool.md`](docs/tool.md).
La logica di dominio è in `src/pw26/backend/servizi.py`, indipendente dal protocollo; il server MCP è un adattatore sottile.
Il modello non accede mai alla base dati: può solo invocare questi tool.

**Sicurezza del server HTTP.** Il server non ha autenticazione e la conferma umana sta nell'harness, non nel server:
un client MCP qualsiasi che raggiunge la porta può invocare i tool di scrittura. Per questo in HTTP ascolta di default
solo su `127.0.0.1`; in rete va usato solo con dati sintetici e preferibilmente con `--sola-lettura`. Un'installazione
aziendale richiede autenticazione e autorizzazione per operatore sul server, TLS e conferme verificate lato server
(vedi [`docs/revisione-tecnica.md`](docs/revisione-tecnica.md)).

**Annullamento.** `annulla_prenotazione` non cancella nulla: come nel gestionale di riferimento registra uno storno
contabile, cioè una prenotazione collegata (`id_prenotazione_master`) con le stesse righe a quantità negativa, causale
di annullamento e importi originari; se la prenotazione era pagata lo storno porta un pagamento negativo (somma da
restituire). Il rimborso al cliente è un'operazione separata, non eseguita dall'agente. Tutto avviene in una
transazione SQLite `BEGIN IMMEDIATE`, che impedisce doppi storni e overbooking con richieste concorrenti. Lo storno
contiene le righe di penale calcolate dal sistema (parametri della tratta e ore mancanti alla partenza).

**Prenotazione e pagamento (PayByLink simulato).** `crea_prenotazione` registra la prenotazione in attesa di
pagamento (senza numero, non occupa posti); `genera_link_pagamento` restituisce il link con l'importo calcolato dal
sistema. Il cliente paga sul gateway, che notifica il gestionale: il sistema registra il pagamento, ricontrolla i posti,
assegna il numero e conferma. Nessun tool registra pagamenti o conferma: il gateway è simulato fuori dall'agente.
Prezzi IVA inclusa, aliquota per biglietto e tratta, riepilogo con scorporo.

```bash
uv run python -m pw26.backend.pagamenti paga <codice-o-link>              # il cliente paga: conferma automatica
uv run python -m pw26.backend.pagamenti paga <codice> --fallito           # pagamento rifiutato
uv run python -m pw26.backend.pagamenti paga <codice> --importo 10        # importo non corrispondente
uv run python -m pw26.backend.pagamenti scadi                             # job: chiude i link scaduti (60 min)
```

### Agente

```bash
brew install ollama && ollama pull qwen3:1.7b                    # modello locale leggero (1,4 GB)
uv run python -m pw26.harness.cli --modello ollama:qwen3:1.7b    # chat da terminale (server MCP in-process)
uv run python -m pw26.harness.cli --server http://<host>:8765/mcp   # contro il server dimostrativo
PW26_MODELLO=openai:<modello> PW26_OPENAI_URL=<url>/v1 PW26_OPENAI_KEY=<chiave> uv run python -m pw26.harness.cli
```

Variabili utili: `PW26_CONTESTO` (finestra in token, default 8192), `PW26_PENSA=1` (ragionamento dei modelli "thinking",
registrato solo nel log), `PW26_DB` (base dati alternativa). Per i modelli Qwen3 da 4B in su usare le varianti
`-instruct`: quelle "thinking" ragionano sempre e sono molto più lente.

| Requisito traccia | Dove |
|---|---|
| Ciclo agentico scritto a mano, max iterazioni, arresti espliciti | `harness/agente.py` (`risposta_finale`, `max_iterazioni`, `troppi_errori`, `errore_modello`) |
| Tool inesistenti, falliti, parametri non validi | `Agente._esegui_tool` → errore restituito al modello per l'autocorrezione |
| Conferma prima delle scritture (human-in-the-loop) | ogni tool non dichiarato `read_only_hint` → callback `conferma`; si eseguono i parametri confermati, le scritture identiche già eseguite sono rifiutate |
| Log strutturato con token | `harness/registro.py` → `logs/<sessione>.jsonl` |
| Astrazione dal fornitore | `harness/modello.py`: `OllamaFornitore`, `OpenAICompatibileFornitore`, `FintoFornitore` (test) |

Oltre ai requisiti, dopo ogni risposta l'harness mostra le **operazioni sui dati realmente eseguite** e segnala le
incoerenze (`verifica_risposta`): azioni dichiarate ma non eseguite, orari assenti dai risultati dei tool, prenotazione
dichiarata confermata o pagata senza che un risultato del backend lo attesti, link non restituiti dai tool. Una risposta
incoerente, o che annuncia un'operazione senza eseguirla, viene rimandata al modello (al massimo 2 volte) prima di
arrivare all'operatore; limite di 12 passi.

### Scenari di test

```bash
uv run python -m pw26.harness.scenari --modello ollama:qwen3:1.7b            # 18 scenari, qualche minuto
uv run python -m pw26.harness.scenari --modello ollama:qwen3:1.7b --solo S04,S05
uv run python -m pw26.harness.scenari --modello ollama:qwen3:1.7b --etichetta revisione   # non sovrascrive le esecuzioni precedenti
```

Ogni scenario parte da una copia pulita della base dati; le verifiche automatiche controllano tool usati, risposta e
stato del DB. Risultati in `docs/risultati/` (esecuzione iniziale `*_prima.*` ed esecuzione dopo le correzioni), log
JSONL per scenario in `logs/scenari/`.

| Esecuzione | Scenari | Superati | Parziali | Falliti |
|---|---|---|---|---|
| qwen3:1.7b, iniziale | 14 | 8 | 5 | 1 |
| qwen3:1.7b, dopo le correzioni | 14 | 9 | 4 | 1 |
| qwen3:4b-instruct, controlli estesi | 14 | 11 | 2 | 1 |
| qwen3:1.7b, revisione delle logiche di annullamento | 15 | 10 | 5 | 0 |
| qwen3:4b-instruct, revisione delle logiche di annullamento | 15 | 12 | 2 | 1 |
| qwen3:1.7b, prenotazione con pagamento (PayByLink simulato) | 18 | 10 | 8 | 0 |
| qwen3:4b-instruct, prenotazione con pagamento (PayByLink simulato) | 18 | 15 | 3 | 0 |
| qwen3:1.7b, con autocorrezione dell'harness | 18 | 12 | 6 | 0 |
| qwen3:4b-instruct, con autocorrezione dell'harness | 18 | **18** | 0 | 0 |
| qwen3:1.7b, dopo i test in conversazione | 18 | 10 | 8 | 0 |
| qwen3:4b-instruct, dopo i test in conversazione | 18 | **18** | 0 | 0 |

La richiesta di conferma in riga di comando mostra data, ora, tratta e importo letti dal backend, e segnala una corsa
che nessuna ricerca della sessione ha restituito (probabile identificativo inventato dal modello).

Le righe `*_revisione.md` sono successive allo storno contabile (S15), le `*_paybylink.md` al flusso di pagamento (S16–S18), le `*_autocorrezione.md` all'autocorrezione e alla correzione dell'attesa di S02; le
precedenti restano come storico. Una sola esecuzione per modello: il confronto è indicativo (vedi
[`docs/revisione-tecnica.md`](docs/revisione-tecnica.md)).

### Dati

| Tipo | Origine |
|---|---|
| Struttura (32 tabelle) | Derivata dal nucleo di un gestionale di biglietteria reale (`src/pw26/backend/schema.sql`) |
| Riferimento: porti, navi, tratte, orari 2026, configurazioni, listini | `data/riferimento/*.csv` |
| Prezzi | Medie aggregate perturbate ±8% e arrotondate (`data/calibrazione.json`) |
| Clienti, targhe, prenotazioni, biglietti, pagamenti | **Generati** con Faker, calibrati solo su quote percentuali aggregate |

Il generatore rispetta i vincoli della biglietteria di riferimento: biglietti vendibili = listino della corsa ∩ configurazione nave, capacità per sezione, totale pagamento = somma righe, biglietti emessi solo per corse già partite, prenotazioni in attesa di pagamento (stato 1) con pagamento non concluso. Un piccolo campione dimostrativo (non calibrato) di prenotazioni confermate e non emesse viene annullato con la stessa funzione del dominio, così gli storni sono coerenti per costruzione.

## Documentazione e relazione

| Cosa | Dove |
|---|---|
| Documentazione dei tool (schemi, esempi reali) | [`docs/tool.md`](docs/tool.md) |
| Diagrammi UML ed ER (Mermaid, SVG, PNG) | [`docs/diagrammi/`](docs/diagrammi/diagrammi.md) |
| Screenshot della CLI con i log delle sessioni | [`docs/screenshot/`](docs/screenshot) |
| Relazione (sorgente) | [`docs/relazione/PW26_relazione.md`](docs/relazione/PW26_relazione.md); `relazione.md` è la versione precedente alla revisione |
| Revisione tecnica e funzionale | [`docs/revisione-tecnica.md`](docs/revisione-tecnica.md) |
| Relazione impaginata nel template ufficiale | `docs/relazione/PW26_relazione.docx` |

```bash
uv run --with python-docx python docs/relazione/impagina.py      # rigenera il .docx da PW26_relazione.md
```

## Uso di assistenti AI

Come richiesto dalla traccia, l'uso di assistenti AI per programmazione e stesura è dichiarato in
[`docs/uso-ai.md`](docs/uso-ai.md) e nel rapporto.
