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

Avanzamento obiettivo: 5–8% al giorno. Ogni milestone è verificabile (test o artefatto).

| # | Milestone | Peso | Entro |
|---|---|---|---|
| M0 | Repository, struttura, piano | 5% | 27/11 |
| M1 | Schema ER + base dati + dati sintetici | 10% | 02/12 |
| M2 | Server MCP: 5 tool con schema I/O + test | 15% | 07/12 |
| — | *Pausa esami 08–14/12* | — | — |
| M3 | Astrazione provider (Ollama + cloud free tier) | 10% | 17/12 |
| M4 | Ciclo agentico: max iterazioni, stop, errori, HITL | 15% | 22/12 |
| M5 | Log strutturato JSONL con token + CLI | 5% | 24/12 |
| M6 | 10+ scenari eseguiti, log e screenshot | 10% | 03/01 |
| M7 | Diagrammi UML (casi d'uso, classi, sequenza) + ER | 10% | 07/01 |
| M8 | Rapporto: contesto, design, snippet, analisi costi/benefici | 15% | 14/01 |
| M9 | Consegna per pre-valutazione | 5% | 16/01 |
| — | Revisioni dopo il feedback (entro 01/02) | — | 15/02 |

## Installazione

```bash
uv sync
uv run python -m pw26.backend.genera          # crea data/golfo.db (≈6.000 prenotazioni sintetiche)
uv run pytest -q                              # test
```

### Dati

| Tipo | Origine |
|---|---|
| Struttura (29 tabelle) | Identica al nucleo della biglietteria reale di riferimento (`src/pw26/backend/schema.sql`) |
| Riferimento: porti, navi, tratte, orari 2026, configurazioni, listini | `data/riferimento/*.csv` |
| Prezzi | Medie aggregate perturbate ±8% e arrotondate (`data/calibrazione.json`) |
| Clienti, targhe, prenotazioni, biglietti, pagamenti | **Generati** con Faker, calibrati solo su quote percentuali aggregate |

Il generatore rispetta i vincoli della biglietteria di riferimento: biglietti vendibili = listino della corsa ∩ configurazione nave, capacità per sezione, totale pagamento = somma righe, biglietti emessi solo per corse già partite.

## Uso di assistenti AI

Come richiesto dalla traccia, l'uso di assistenti AI per programmazione e stesura è dichiarato nel rapporto (`docs/`).
