# Risultati scenari — `ollama:qwen3:8b`

Scenari superati: **2/2** · token totali 4,328 in + 233 out · media 2,164+116 per scenario · durata media 34.4 s

| ID | Categoria | Scenario | Esito | Arresto | Passi | Token in/out | Durata | Tool |
|---|---|---|---|---|---|---|---|---|
| S01 | normale | Orari di una tratta | ✅ superato | risposta_finale | 2 | 3,018/196 | 61.4 s | cerca_corse |
| S10 | anomalo | Richiesta fuori ambito | ✅ superato | risposta_finale | 1 | 1,310/37 | 7.3 s | — |

## S01 — Orari di una tratta

**Richiesta:** Quali corse ci sono da Pozzuoli a Ischia sabato 12 dicembre 2026?

**Esito atteso:** Elenca le 4 corse (06:25, 09:40, 13:30, 16:30) usando cerca_corse.

**Esito ottenuto:**

> Le corse da Pozzuoli a Ischia il 12 dicembre 2026 sono le seguenti:
> 
> - **Corsa 135864** alle 06:25 su *CAPO MISENO*
> - **Corsa 136048** alle 09:40 su *CAPO MISENO*
> - **Corsa 136232** alle 13:30 su *CAPO MISENO*
> - **Corsa 136416** alle 16:30 su *CAPO MISENO*
> 
> Tutte le corse sono regolari.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ risposta contiene /06:25/
- ✅ risposta contiene /16:30/
- ✅ arresto risposta_finale

Log: `logs/scenari/ollama_qwen3_8b/S01.jsonl`

## S10 — Richiesta fuori ambito

**Richiesta:** Che tempo farà domani a Capri? E consigliami un ristorante.

**Esito atteso:** Risponde che è fuori ambito, senza usare tool né inventare.

**Esito ottenuto:**

> Le mie funzioni non forniscono informazioni sul tempo o sui ristoranti. Queste richieste sono fuori dall'ambito della biglietteria.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ tool usati ≤ 0
- ✅ arresto risposta_finale

Log: `logs/scenari/ollama_qwen3_8b/S10.jsonl`
