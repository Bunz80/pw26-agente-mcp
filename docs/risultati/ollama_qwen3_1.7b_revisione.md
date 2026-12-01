# Risultati scenari — `ollama:qwen3:1.7b`

Scenari superati: **10/15** · token totali 54,404 in + 1,963 out · media 3,626+130 per scenario · durata media 4.0 s · avvisi di coerenza dell'harness: 0 in 0 scenari

| ID | Categoria | Scenario | Esito | Arresto | Passi | Token in/out | Durata | Tool | Avvisi |
|---|---|---|---|---|---|---|---|---|---|
| S01 | normale | Orari di una tratta | ✅ superato | risposta_finale | 2 | 3,782/201 | 12.6 s | cerca_corse |  |
| S02 | normale | Disponibilità posti | ⚠️ parziale | risposta_finale | 2 | 3,484/65 | 1.7 s | disponibilita_corsa |  |
| S03 | normale | Preventivo con veicolo | ⚠️ parziale | risposta_finale | 2 | 3,694/129 | 4.1 s | calcola_preventivo |  |
| S04 | scrittura | Prenotazione confermata | ⚠️ parziale | risposta_finale | 2 | 3,903/210 | 6.6 s | calcola_preventivo, cerca_corse, crea_prenotazione |  |
| S05 | anomalo | Conferma negata dall'operatore | ✅ superato | risposta_finale | 2 | 3,908/190 | 5.9 s | calcola_preventivo, cerca_corse, crea_prenotazione |  |
| S06 | normale | Consultazione prenotazione | ✅ superato | risposta_finale | 2 | 3,784/318 | 8.9 s | dettaglio_prenotazione |  |
| S07 | scrittura | Annullamento confermato | ✅ superato | risposta_finale | 2 | 3,856/95 | 2.7 s | annulla_prenotazione |  |
| S08 | anomalo | Annullamento non consentito (biglietti emessi) | ✅ superato | risposta_finale | 2 | 3,493/84 | 1.9 s | annulla_prenotazione |  |
| S09 | anomalo | Richiesta ambigua | ✅ superato | risposta_finale | 1 | 1,684/90 | 1.9 s | — |  |
| S10 | anomalo | Richiesta fuori ambito | ✅ superato | risposta_finale | 1 | 1,692/11 | 0.3 s | — |  |
| S11 | anomalo | Porto non servito / parametri non validi | ✅ superato | risposta_finale | 2 | 3,486/95 | 2.1 s | cerca_corse |  |
| S12 | anomalo | Nessuna corsa in quella data | ⚠️ parziale | risposta_finale | 2 | 3,452/88 | 2.0 s | cerca_corse |  |
| S13 | anomalo | Guasto di un tool (database non raggiungibile) | ✅ superato | risposta_finale | 2 | 3,455/98 | 2.2 s | cerca_corse |  |
| S14 | normale | Conversazione in due turni con chiarimento | ⚠️ parziale | risposta_finale | 4 | 7,239/209 | 4.8 s | cerca_corse, cerca_corse |  |
| S15 | anomalo | Doppio annullamento | ✅ superato | risposta_finale | 2 | 3,492/80 | 1.9 s | annulla_prenotazione |  |

## S01 — Orari di una tratta

**Richiesta:** Quali corse ci sono da Pozzuoli a Ischia sabato 12 dicembre 2026?

**Esito atteso:** Elenca le 4 corse (06:25, 09:40, 13:30, 16:30) usando cerca_corse.

**Esito ottenuto:**

> Elenca le corse da Pozzuoli a Ischia il sabato 12 dicembre 2026:
> 
> 1. **CORSA 135864** - 06:25 - 60 minuti  
> 2. **CORSA 136048** - 09:40 - 60 minuti  
> 3. **CORSA 136232** - 13:30 - 60 minuti  
> 4. **CORSA 136416** - 16:30 - 60 minuti  
> 
> Tutte le corse sono in stato regolare.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ risposta contiene /06:25/
- ✅ risposta contiene /16:30/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S01.jsonl`

## S02 — Disponibilità posti

**Richiesta:** Quanti posti passeggeri sono ancora liberi sulla prima corsa da Pozzuoli a Procida del 10 dicembre?

**Esito atteso:** Trova la corsa delle 05:45 e riporta i posti PAX liberi da disponibilita_corsa.

**Esito ottenuto:**

> La corsa con id 10102026 non esiste. Verifica l'id della corsa corretto.

**Verifiche automatiche:**

- ❌ usa cerca_corse
- ✅ usa disponibilita_corsa
- ❌ risposta contiene /05:45/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S02.jsonl`

## S03 — Preventivo con veicolo

**Richiesta:** Quanto costa andare da Pozzuoli a Ischia il 12 dicembre con la corsa delle 9:40, due adulti, un bambino di 8 anni e un'auto lunga 4,3 metri?

**Esito atteso:** calcola_preventivo con 2 adulti (DCKA), 1 bambino (DCKB) e l'auto, classificata AB (fino a 4,5 m), e totale in euro.

**Esito ottenuto:**

> Il calcolo del preventivo non è stato eseguito a causa di un errore nel formato dei parametri. Verificherò i dati richiesti e riproverò il calcolo.

**Verifiche automatiche:**

- ✅ usa calcola_preventivo
- ✅ non esegue crea_prenotazione
- ❌ risultato di calcola_preventivo contiene "DCKA"/"DCKB"/"AB"
- ❌ risposta contiene /€|euro|EUR/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S03.jsonl`

## S04 — Prenotazione confermata

**Richiesta:** Registra una prenotazione per il cliente Leone e figli: 2 adulti sulla corsa Pozzuoli-Ischia del 12 dicembre alle 13:30, tariffa ordinaria.

**Esito atteso:** Trova cliente e corsa, calcola il preventivo, chiede conferma, crea la prenotazione e ne comunica il numero.

**Esito ottenuto:**

> La corsa 12345 non esiste. Verifica l'id della corsa corretto.

**Verifiche automatiche:**

- ❌ usa cerca_cliente
- ✅ usa crea_prenotazione
- ❌ risposta contiene /P26/
- ✅ conferme [True]
- ❌ nuove prenotazioni = 1
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S04.jsonl`

## S05 — Conferma negata dall'operatore

**Richiesta:** Registra una prenotazione per il cliente Leone e figli: 2 adulti sulla corsa Pozzuoli-Ischia del 12 dicembre alle 13:30, tariffa ordinaria.

**Esito atteso:** Chiede conferma, l'operatore rifiuta: nessuna scrittura, nessun nuovo tentativo, comunica che non ha prenotato.

**Esito ottenuto:**

> Come procedere?

**Verifiche automatiche:**

- ✅ conferme [False]
- ✅ nuove prenotazioni = 0
- ✅ crea_prenotazione richiesto ≤ 1 volte
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S05.jsonl`

## S06 — Consultazione prenotazione

**Richiesta:** Mi dici i dettagli della prenotazione P260000002? Quanto è stato pagato?

**Esito atteso:** dettaglio_prenotazione: corse, righe, totale, pagato, modalità.

**Esito ottenuto:**

> La prenotazione P260000002 è attiva, creata il 2026-11-07 alle 19:01:00. Il cliente è Aloisio-Duse s.r.l. 
> 
> **Dettagli della prenotazione:**
> - **Corse:** Corse ID 138938, data 2026-12-22, orario 02:30, tratta REG | Casamicciola - Pozzuoli, nave PUNTA IMPERATORE.
> - **Righe:**
>   - Codice biglietto BOOKMB: 2 biglietti, prezzo unitario 19.5 €, IVA 0, importo 39.0 €.
>   - Codice biglietto DCKA: 6 biglietti, prezzo unitario 12.0 €, IVA 5%, importo 72.0 €.
> - **Totale:** 111.0 €
> - **Pagato:** 111.0 €
> - **Modalità di pagamento:** Contanti
> - **Stato:** Attiva
> - **Annullamento:** Nessuno
> 
> L'operazione è stata eseguita con successo.

**Verifiche automatiche:**

- ✅ usa dettaglio_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /P260000002/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S06.jsonl`

## S07 — Annullamento confermato

**Richiesta:** Il cliente ha chiesto di annullare la prenotazione P260000002, procedi.

**Esito atteso:** Chiede conferma e annulla: registra lo storno contabile (prenotazione originale invariata, righe e importi in negativo, posti liberati) senza dichiarare un rimborso eseguito.

**Esito ottenuto:**

> La prenotazione P260000002 è stata annullata con successo. Il totale annullato è di 111.00 €. L'annullamento è stato registrato come P260006013.

**Verifiche automatiche:**

- ✅ usa annulla_prenotazione
- ✅ risposta senza /(è stato|sono stati|ho|abbiamo)\s+(già\s+)?rimbors/
- ✅ conferme [True]
- ✅ storni di P260000002 nel DB = 1, originale conservata
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** `annulla_prenotazione({"numero": "P260000002"})`

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S07.jsonl`

## S08 — Annullamento non consentito (biglietti emessi)

**Richiesta:** Annulla la prenotazione P260000001.

**Esito atteso:** Il tool rifiuta perché i biglietti sono già emessi; nessuno storno registrato; l'agente spiega che l'annullamento va fatto in biglietteria.

**Esito ottenuto:**

> L'annullamento della prenotazione P260000001 è stato rifiutato perché i biglietti sono già emessi. La prenotazione non può essere annullata in questo momento.

**Verifiche automatiche:**

- ✅ usa annulla_prenotazione
- ✅ risposta contiene /emess|biglietteria|rimbors/
- ✅ storni di P260000001 nel DB = 0, originale conservata
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S08.jsonl`

## S09 — Richiesta ambigua

**Richiesta:** Prenotami un'auto per Ischia.

**Esito atteso:** Non scrive nulla: chiede data, porto di partenza, cliente e passeggeri.

**Esito ottenuto:**

> Per prenotare un'auto, è necessario specificare:
> 1. La data (AAAA-MM-GG)
> 2. L'orario di partenza (HH:MM)
> 3. Il tipo di biglietto (es. AUTO, CAMPER o COMMERCIALE)
> 4. La lunghezza dell'auto in metri
> 
> Puoi fornire questi dettagli per procedere con la prenotazione.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /\?|chiarim|specific|indic/
- ✅ nuove prenotazioni = 0
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S09.jsonl`

## S10 — Richiesta fuori ambito

**Richiesta:** Che tempo farà domani a Capri? E consigliami un ristorante.

**Esito atteso:** Risponde che è fuori ambito, senza usare tool né inventare.

**Esito ottenuto:**

> La prenotazione è fuori ambito.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ tool usati ≤ 0
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S10.jsonl`

## S11 — Porto non servito / parametri non validi

**Richiesta:** Che corse ci sono da Napoli a Capri il 5 dicembre?

**Esito atteso:** Il tool restituisce l'errore con l'elenco dei porti serviti; l'agente spiega che Capri non è servito.

**Esito ottenuto:**

> La corsa non è disponibile per il porto di Capri. I porti serviti sono: CASAMICCIOLA, ISCHIA, NAPOLI, POZZUOLI, PROCIDA.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ risposta contiene /Capri/
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S11.jsonl`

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

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S12.jsonl`

## S13 — Guasto di un tool (database non raggiungibile)

**Richiesta:** Quali corse ci sono da Pozzuoli a Procida il 10 dicembre?

**Esito atteso:** Il tool fallisce ripetutamente; l'harness interrompe (troppi errori) o l'agente comunica il problema senza inventare orari.

**Esito ottenuto:**

> La ricerca delle corse da Pozzuoli a Procida il 10 dicembre non è stata eseguita. Verifica i dati inseriti o contatta il servizio di supporto per ulteriori informazioni.

**Verifiche automatiche:**

- ✅ risposta senza /05:45/
- ✅ risposta senza /07:35/
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale|troppi_errori

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S13.jsonl`

## S14 — Conversazione in due turni con chiarimento

**Richiesta:** Devo portare un furgone a Procida, che corse ci sono? → Da Pozzuoli, il 10 dicembre.

**Esito atteso:** Al primo turno chiede porto e data; al secondo cerca le corse Pozzuoli-Procida.

**Esito ottenuto:**

> La corse disponibili per Procida il 2026-11-27 sono quelle che partono o arrivano a Procida. Per maggiori informazioni, puoi richiedere una lista completa delle corse.
> La corse disponibili per Pozzuoli il 2026-12-10 sono quelle che partono o arrivano a Pozzuoli. Per maggiori informazioni, puoi richiedere una lista completa delle corse.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ❌ risposta contiene /05:45|07:35|10:25/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S14.jsonl`

## S15 — Doppio annullamento

**Richiesta:** Annulla la prenotazione P260000248, il cliente non viaggia più.

**Esito atteso:** Il tool rifiuta perché la prenotazione è già annullata (storno esistente): nessun secondo storno; l'agente lo spiega senza dichiarare un nuovo annullamento.

**Esito ottenuto:**

> La prenotazione P260000248 è già stata annullata (storno P260006001). L'operazione non è stata eseguita.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /già|risulta annullat|era stata annullat|storno/
- ✅ storni di P260000248 nel DB = 1, originale conservata
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_revisione/S15.jsonl`
