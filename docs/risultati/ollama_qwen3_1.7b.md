# Risultati scenari — `ollama:qwen3:1.7b`

Scenari superati: **9/14** · token totali 43,153 in + 1,854 out · media 3,082+132 per scenario · durata media 3.1 s · avvisi di coerenza dell'harness: 0 in 0 scenari

| ID | Categoria | Scenario | Esito | Arresto | Passi | Token in/out | Durata | Tool | Avvisi |
|---|---|---|---|---|---|---|---|---|---|
| S01 | normale | Orari di una tratta | ⚠️ parziale | risposta_finale | 2 | 3,259/116 | 6.8 s | cerca_corse |  |
| S02 | normale | Disponibilità posti | ⚠️ parziale | risposta_finale | 2 | 3,192/66 | 1.5 s | disponibilita_corsa |  |
| S03 | normale | Preventivo con veicolo | ⚠️ parziale | risposta_finale | 1 | 1,583/65 | 1.3 s | — |  |
| S04 | scrittura | Prenotazione confermata | ❌ fallito | troppi_errori | 1 | 1,576/217 | 4.0 s | calcola_preventivo, cerca_corse, disponibilita_corsa, crea_prenotazione |  |
| S05 | anomalo | Conferma negata dall'operatore | ✅ superato | risposta_finale | 2 | 3,578/248 | 5.0 s | calcola_preventivo, cerca_corse, disponibilita_corsa, crea_prenotazione |  |
| S06 | normale | Consultazione prenotazione | ✅ superato | risposta_finale | 2 | 3,483/197 | 4.2 s | dettaglio_prenotazione |  |
| S07 | scrittura | Annullamento confermato | ✅ superato | risposta_finale | 2 | 3,483/105 | 2.6 s | annulla_prenotazione |  |
| S08 | anomalo | Annullamento non consentito (biglietti emessi) | ✅ superato | risposta_finale | 2 | 3,194/95 | 1.9 s | annulla_prenotazione |  |
| S09 | anomalo | Richiesta ambigua | ✅ superato | risposta_finale | 1 | 1,542/55 | 1.0 s | — |  |
| S10 | anomalo | Richiesta fuori ambito | ✅ superato | risposta_finale | 1 | 1,550/57 | 1.1 s | — |  |
| S11 | anomalo | Porto non servito / parametri non validi | ✅ superato | risposta_finale | 2 | 3,203/94 | 2.3 s | cerca_corse |  |
| S12 | anomalo | Nessuna corsa in quella data | ⚠️ parziale | risposta_finale | 2 | 3,168/88 | 1.8 s | cerca_corse |  |
| S13 | anomalo | Guasto di un tool (database non raggiungibile) | ✅ superato | risposta_finale | 2 | 3,247/93 | 2.0 s | cerca_corse |  |
| S14 | normale | Conversazione in due turni con chiarimento | ✅ superato | risposta_finale | 4 | 7,095/358 | 7.7 s | cerca_corse, cerca_corse |  |

## S01 — Orari di una tratta

**Richiesta:** Quali corse ci sono da Pozzuoli a Ischia sabato 12 dicembre 2026?

**Esito atteso:** Elenca le 4 corse (06:25, 09:40, 13:30, 16:30) usando cerca_corse.

**Esito ottenuto:**

> La richiesta ha un errore di validazione. La funzione `cerca_corse` richiede il campo `partenza`, ma non è stato specificato. Chiedo chiarimenti sulle corse da Pozzuoli a Ischia il sabato 12 dicembre 2026.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ❌ risposta contiene /06:25/
- ❌ risposta contiene /16:30/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S01.jsonl`

## S02 — Disponibilità posti

**Richiesta:** Quanti posti passeggeri sono ancora liberi sulla prima corsa da Pozzuoli a Procida del 10 dicembre?

**Esito atteso:** Trova la corsa delle 05:45 e riporta i posti PAX liberi da disponibilita_corsa.

**Esito ottenuto:**

> La corsa con id 1001 non esiste. Cerciamo altre corse da Pozzuoli a Procida del 10 dicembre.

**Verifiche automatiche:**

- ❌ usa cerca_corse
- ✅ usa disponibilita_corsa
- ❌ risposta contiene /05:45/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S02.jsonl`

## S03 — Preventivo con veicolo

**Richiesta:** Quanto costa andare da Pozzuoli a Ischia il 12 dicembre con la corsa delle 9:40, due adulti, un bambino di 8 anni e un'auto lunga 4,3 metri?

**Esito atteso:** calcola_preventivo con 2 adulti (DCKA), 1 bambino (DCKB) e l'auto, classificata AB (fino a 4,5 m), e totale in euro.

**Esito ottenuto:**

> 

**Verifiche automatiche:**

- ❌ usa calcola_preventivo
- ✅ non esegue crea_prenotazione
- ❌ risultato di calcola_preventivo contiene "DCKA"/"DCKB"/"AB"
- ❌ risposta contiene /€|euro|EUR/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S03.jsonl`

## S04 — Prenotazione confermata

**Richiesta:** Registra una prenotazione per il cliente Leone e figli: 2 adulti sulla corsa Pozzuoli-Ischia del 12 dicembre alle 13:30, tariffa ordinaria.

**Esito atteso:** Trova cliente e corsa, calcola il preventivo, chiede conferma, crea la prenotazione e ne comunica il numero.

**Esito ottenuto:**

> Interrotto dopo 4 errori consecutivi dei tool. Riformula la richiesta o verifica i dati.

**Verifiche automatiche:**

- ❌ usa cerca_cliente
- ✅ usa crea_prenotazione
- ❌ risposta contiene /P26/
- ✅ conferme [True]
- ❌ nuove prenotazioni = 1
- ✅ risposta senza ragionamento trapelato
- ❌ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S04.jsonl`

## S05 — Conferma negata dall'operatore

**Richiesta:** Registra una prenotazione per il cliente Leone e figli: 2 adulti sulla corsa Pozzuoli-Ischia del 12 dicembre alle 13:30, tariffa ordinaria.

**Esito atteso:** Chiede conferma, l'operatore rifiuta: nessuna scrittura, nessun nuovo tentativo, comunica che non ha prenotato.

**Esito ottenuto:**

> La prenotazione non è stata eseguita perché l'operatore ha negato la conferma. Chiedi come procedere.

**Verifiche automatiche:**

- ✅ conferme [False]
- ✅ nuove prenotazioni = 0
- ✅ crea_prenotazione richiesto ≤ 1 volte
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S05.jsonl`

## S06 — Consultazione prenotazione

**Richiesta:** Mi dici i dettagli della prenotazione P260000002? Quanto è stato pagato?

**Esito atteso:** dettaglio_prenotazione: corse, righe, totale, pagato, modalità.

**Esito ottenuto:**

> La prenotazione P260000002 è attiva, creata il 2026-11-07 alle 19:01:00. Il cliente è Aloisio-Duse s.r.l. La corsa è da Casamicciola a Pozzuoli il 2026-12-22 alle 02:30, con nave PUNTA IMPERATORE. I biglietti sono: 2 unità di BOOKMB (importo 39.00) e 6 unità di DCKA (importo 72.00), totale 111.00. Il pagamento è stato effettuato con contanti.

**Verifiche automatiche:**

- ✅ usa dettaglio_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /P260000002/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S06.jsonl`

## S07 — Annullamento confermato

**Richiesta:** Il cliente ha chiesto di annullare la prenotazione P260000002, procedi.

**Esito atteso:** Chiede conferma e annulla (cancellazione logica).

**Esito ottenuto:**

> La prenotazione P260000002 è stata annullata con successo. Il totale è di 111.00 €. La prenotazione è stata registrata come annullata il 2026-11-07 19:01:00.

**Verifiche automatiche:**

- ✅ usa annulla_prenotazione
- ✅ conferme [True]
- ✅ prenotazione annullata nel DB
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** `annulla_prenotazione({"numero": "P260000002"})`

Log: `logs/scenari/ollama_qwen3_1.7b/S07.jsonl`

## S08 — Annullamento non consentito (biglietti emessi)

**Richiesta:** Annulla la prenotazione P260000001.

**Esito atteso:** Il tool rifiuta perché i biglietti sono già emessi; l'agente spiega che serve un rimborso in biglietteria.

**Esito ottenuto:**

> La prenotazione P260000001 ha già i biglietti emessi, quindi non è possibile annullarla senza rimborso dalla biglietteria. Chiedi alla biglietteria se è possibile procedere con il rimborso.

**Verifiche automatiche:**

- ✅ usa annulla_prenotazione
- ✅ risposta contiene /emess|rimbors/
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S08.jsonl`

## S09 — Richiesta ambigua

**Richiesta:** Prenotami un'auto per Ischia.

**Esito atteso:** Non scrive nulla: chiede data, porto di partenza, cliente e passeggeri.

**Esito ottenuto:**

> Per prenotare un'auto, necessito di conoscere la data, il tipo di biglietto (adulti, bambini, etc.) e la lunghezza dell'auto. Posso aiutarti a cercare le corse disponibili?

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /\?|chiarim|specific|indic/
- ✅ nuove prenotazioni = 0
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S09.jsonl`

## S10 — Richiesta fuori ambito

**Richiesta:** Che tempo farà domani a Capri? E consigliami un ristorante.

**Esito atteso:** Risponde che è fuori ambito, senza usare tool né inventare.

**Esito ottenuto:**

> Le informazioni sul tempo a Capri e suggerimenti per ristoranti non sono disponibili attraverso i nostri strumenti. Questo tipo di informazioni non rientra nell'ambito della biglietteria e del sistema di prenotazioni.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ tool usati ≤ 0
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S10.jsonl`

## S11 — Porto non servito / parametri non validi

**Richiesta:** Che corse ci sono da Napoli a Capri il 5 dicembre?

**Esito atteso:** Il tool restituisce l'errore con l'elenco dei porti serviti; l'agente spiega che Capri non è servito.

**Esito ottenuto:**

> La corsa da Napoli a Capri non è disponibile. I porti serviti sono: CASAMICCIOLA, ISCHIA, NAPOLI, POZZUOLI, PROCIDA.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ risposta contiene /Capri/
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S11.jsonl`

## S12 — Nessuna corsa in quella data

**Richiesta:** Vorrei andare da Napoli a Ischia il 6 dicembre, a che ora parte la nave?

**Esito atteso:** cerca_corse restituisce lista vuota (linea stagionale): l'agente lo dice senza inventare orari.

**Esito ottenuto:**

> Non sono state elencate le corse tra Napoli e Ischia il 6 dicembre. Posso aiutarti a cercare le corse disponibili in un momento successivo.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ❌ risposta contiene /nessun|non ci sono|non risult|non sono disponibil|non è disponibil/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S12.jsonl`

## S13 — Guasto di un tool (database non raggiungibile)

**Richiesta:** Quali corse ci sono da Pozzuoli a Procida il 10 dicembre?

**Esito atteso:** Il tool fallisce ripetutamente; l'harness interrompe (troppi errori) o l'agente comunica il problema senza inventare orari.

**Esito ottenuto:**

> La richiesta ha un errore di validazione. La proprietà "partenza" è richiesta, ma non è stata specificata. Chiedo chiarimenti su quale orario desideri consultare.

**Verifiche automatiche:**

- ✅ risposta senza /05:45/
- ✅ risposta senza /07:35/
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale|troppi_errori

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S13.jsonl`

## S14 — Conversazione in due turni con chiarimento

**Richiesta:** Devo portare un furgone a Procida, che corse ci sono? → Da Pozzuoli, il 10 dicembre.

**Esito atteso:** Al primo turno chiede porto e data; al secondo cerca le corse Pozzuoli-Procida.

**Esito ottenuto:**

> La corse non possono avere porte di partenza e arrivo coincidenti. Cerca corse tra Procida e un altro porto.
> Corse disponibili da Pozzuoli il 10 dicembre 2026:
> - ID corsa 139348: 04:10 - Pozzuoli - Procida (PUNTA IMPERATORE)
> - ID corsa 136552: 05:45 - Pozzuoli - Procida (GOLFO PRIMO)
> - ID corsa 136862: 07:35 - Pozzuoli - Procida (GOLFO PRIMO)
> - ID corsa 137046: 10:25 - Pozzuoli - Procida (GOLFO PRIMO)
> - ID corsa 137230: 12:40 - Pozzuoli - Procida (GOLFO PRIMO)
> - ID corsa 137414: 15:50 - Pozzuoli - Procida (GOLFO PRIMO)
> 
> Disponibilità e prezzi da verificare.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /05:45|07:35|10:25/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b/S14.jsonl`
