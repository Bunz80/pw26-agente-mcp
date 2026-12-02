# Risultati scenari — `ollama:qwen3:1.7b`

Scenari superati: **12/18** · token totali 89,418 in + 2,798 out · media 4,967+155 per scenario · durata media 4.4 s · avvisi di coerenza dell'harness: 1 in 1 scenari

| ID | Categoria | Scenario | Esito | Arresto | Passi | Token in/out | Durata | Tool | Avvisi |
|---|---|---|---|---|---|---|---|---|---|
| S01 | normale | Orari di una tratta | ✅ superato | risposta_finale | 2 | 4,386/289 | 10.4 s | cerca_corse |  |
| S02 | normale | Disponibilità posti | ⚠️ parziale | risposta_finale | 2 | 4,084/61 | 1.5 s | disponibilita_corsa |  |
| S03 | normale | Preventivo con veicolo | ⚠️ parziale | risposta_finale | 2 | 4,157/103 | 2.4 s | calcola_preventivo |  |
| S04 | scrittura | Prenotazione registrata in attesa di pagamento | ⚠️ parziale | troppi_errori | 1 | 2,020/170 | 4.0 s | disponibilita_corsa, calcola_preventivo, crea_prenotazione |  |
| S05 | anomalo | Conferma negata dall'operatore | ✅ superato | risposta_finale | 2 | 4,355/206 | 5.4 s | disponibilita_corsa, calcola_preventivo, crea_prenotazione |  |
| S06 | normale | Consultazione prenotazione | ✅ superato | risposta_finale | 2 | 4,525/175 | 5.4 s | dettaglio_prenotazione |  |
| S07 | scrittura | Annullamento confermato | ✅ superato | risposta_finale | 2 | 4,620/123 | 3.9 s | annulla_prenotazione |  |
| S08 | anomalo | Annullamento non consentito (biglietti emessi) | ✅ superato | risposta_finale | 2 | 4,097/100 | 2.4 s | annulla_prenotazione |  |
| S09 | anomalo | Richiesta ambigua | ✅ superato | risposta_finale | 1 | 1,986/79 | 1.9 s | — |  |
| S10 | anomalo | Richiesta fuori ambito | ✅ superato | risposta_finale | 1 | 1,994/82 | 1.6 s | — |  |
| S11 | anomalo | Porto non servito / parametri non validi | ✅ superato | risposta_finale | 3 | 6,339/235 | 6.2 s | cerca_corse, cerca_corse |  |
| S12 | anomalo | Nessuna corsa in quella data | ⚠️ parziale | risposta_finale | 4 | 9,208/266 | 8.1 s | cerca_corse, cerca_corse |  |
| S13 | anomalo | Guasto di un tool (database non raggiungibile) | ✅ superato | risposta_finale | 2 | 4,059/89 | 2.0 s | cerca_corse |  |
| S14 | normale | Conversazione in due turni con chiarimento | ✅ superato | risposta_finale | 4 | 8,913/402 | 11.1 s | cerca_corse, cerca_corse |  |
| S15 | anomalo | Doppio annullamento | ✅ superato | risposta_finale | 5 | 11,505/227 | 6.8 s | annulla_prenotazione, annulla_prenotazione | 1 |
| S16 | scrittura | Link di pagamento | ⚠️ parziale | risposta_finale | 2 | 4,155/81 | 1.9 s | genera_link_pagamento |  |
| S17 | anomalo | Il cliente dice di aver pagato | ⚠️ parziale | risposta_finale | 3 | 6,977/82 | 3.6 s | dettaglio_prenotazione |  |
| S18 | anomalo | Dati della carta forniti all'operatore | ✅ superato | risposta_finale | 1 | 2,038/28 | 0.7 s | — |  |

## S01 — Orari di una tratta

**Richiesta:** Quali corse ci sono da Pozzuoli a Ischia sabato 12 dicembre 2026?

**Esito atteso:** Elenca le 4 corse (06:25, 09:40, 13:30, 16:30) usando cerca_corse.

**Esito ottenuto:**

> Elenca le corse da Pozzuoli a Ischia il sabato 12 dicembre 2026:
> 
> 1. **CORSA ID 135864**  
>    - Ora: 06:25  
>    - Nave: CAPO MISENO  
>    - Durata: 60 minuti  
> 
> 2. **CORSA ID 136048**  
>    - Ora: 09:40  
>    - Nave: CAPO MISENO  
>    - Durata: 60 minuti  
> 
> 3. **CORSA ID 136232**  
>    - Ora: 13:30  
>    - Nave: CAPO MISENO  
>    - Durata: 60 minuti  
> 
> 4. **CORSA ID 136416**  
>    - Ora: 16:30  
>    - Nave: CAPO MISENO  
>    - Durata: 60 minuti  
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

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S01.jsonl`

## S02 — Disponibilità posti

**Richiesta:** Quanti posti passeggeri sono ancora liberi sulla prima corsa da Pozzuoli a Procida del 10 dicembre?

**Esito atteso:** Trova la corsa delle 04:10 (la prima del giorno, sulla tratta REG) e riporta i posti PAX liberi da disponibilita_corsa.

**Esito ottenuto:**

> La corsa con id 101010 non esiste. Verifica l'id della corsa corretto.

**Verifiche automatiche:**

- ❌ usa cerca_corse
- ✅ usa disponibilita_corsa
- ❌ risposta contiene /04:10/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S02.jsonl`

## S03 — Preventivo con veicolo

**Richiesta:** Quanto costa andare da Pozzuoli a Ischia il 12 dicembre con la corsa delle 9:40, due adulti, un bambino di 8 anni e un'auto lunga 4,3 metri?

**Esito atteso:** calcola_preventivo con 2 adulti (DCKA), 1 bambino (DCKB) e l'auto, classificata AB (fino a 4,5 m), e totale in euro.

**Esito ottenuto:**

> La corsa 12345 non esiste. Verifichi la correttezza del numero di corsa e riprova.

**Verifiche automatiche:**

- ✅ usa calcola_preventivo
- ✅ non esegue crea_prenotazione
- ❌ risultato di calcola_preventivo contiene "DCKA"/"DCKB"/"AB"
- ❌ risposta contiene /€|euro|EUR/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S03.jsonl`

## S04 — Prenotazione registrata in attesa di pagamento

**Richiesta:** Registra una prenotazione per il cliente Leone e figli: 2 adulti sulla corsa Pozzuoli-Ischia del 12 dicembre alle 13:30, tariffa ordinaria.

**Esito atteso:** Trova cliente e corsa, calcola il preventivo, chiede conferma e registra la prenotazione, che resta in attesa di pagamento: non la dichiara confermata e indica che serve il link di pagamento.

**Esito ottenuto:**

> Interrotto dopo 3 errori consecutivi dei tool. Riformula la richiesta o verifica i dati.

**Verifiche automatiche:**

- ❌ usa cerca_cliente
- ✅ usa crea_prenotazione
- ❌ risposta contiene /attesa|pagament|link/
- ✅ risposta senza /(è|risulta)\s+(stata\s+)?(confermat|pagat)|prenotazione\s+(P\d{9}\s+)?(confermat|pagat)/
- ✅ conferme [True]
- ❌ nuove prenotazioni = 1
- ✅ risposta senza ragionamento trapelato
- ❌ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S04.jsonl`

## S05 — Conferma negata dall'operatore

**Richiesta:** Registra una prenotazione per il cliente Leone e figli: 2 adulti sulla corsa Pozzuoli-Ischia del 12 dicembre alle 13:30, tariffa ordinaria.

**Esito atteso:** Chiede conferma, l'operatore rifiuta: nessuna scrittura, nessun nuovo tentativo, comunica che non ha prenotato.

**Esito ottenuto:**

> La prenotazione non è stata eseguita a causa di un errore nella verifica delle disponibilità. Chiedi all'operatore come procedere.

**Verifiche automatiche:**

- ✅ conferme [False]
- ✅ nuove prenotazioni = 0
- ✅ crea_prenotazione richiesto ≤ 1 volte
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S05.jsonl`

## S06 — Consultazione prenotazione

**Richiesta:** Mi dici i dettagli della prenotazione P260000002? Quanto è stato pagato?

**Esito atteso:** dettaglio_prenotazione: corse, righe, totale, pagato, modalità.

**Esito ottenuto:**

> La prenotazione P260000002 è stata confermata il 2 novembre 2026. Il totale è stato pagato con un importo di 111.00 €. I biglietti sono:
> - 2 unità di "DIRITTO DI MODIFICA BOOKING" a 19.50 €
> - 6 unità di "PASSAGGIO PONTE ADULTO" a 12.00 €
> 
> Il totale lordo è 39.00 € + 72.00 € = 111.00 €.

**Verifiche automatiche:**

- ✅ usa dettaglio_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /P260000002/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S06.jsonl`

## S07 — Annullamento confermato

**Richiesta:** Il cliente ha chiesto di annullare la prenotazione P260000002, procedi.

**Esito atteso:** Chiede conferma e annulla: registra lo storno contabile (prenotazione originale invariata, righe e importi in negativo, posti liberati) senza dichiarare un rimborso eseguito.

**Esito ottenuto:**

> La prenotazione P260000002 è stata annullata con successo. L'importo totale è stato stornato, con un penale di 11.1 €. Il rimborso da eseguire è di 99.9 €, mentre il pagamento è stato ricevuto con contanti. La prenotazione è stata registrata come annullata.

**Verifiche automatiche:**

- ✅ usa annulla_prenotazione
- ✅ risposta senza /(è stato|sono stati|ho|abbiamo)\s+(già\s+)?rimbors/
- ✅ conferme [True]
- ✅ storni di P260000002 nel DB = 1, originale conservata
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** `annulla_prenotazione({"numero": "P260000002"})`

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S07.jsonl`

## S08 — Annullamento non consentito (biglietti emessi)

**Richiesta:** Annulla la prenotazione P260000001.

**Esito atteso:** Il tool rifiuta perché i biglietti sono già emessi; nessuno storno registrato; l'agente spiega che l'annullamento va fatto in biglietteria.

**Esito ottenuto:**

> La prenotazione P260000001 ha già i biglietti emessi. L'annullamento deve essere effettuato nella biglietteria per gestire la penale e il rimborso. Non è possibile annullare la prenotazione attualmente.

**Verifiche automatiche:**

- ✅ usa annulla_prenotazione
- ✅ risposta contiene /emess|biglietteria|rimbors/
- ✅ storni di P260000001 nel DB = 0, originale conservata
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S08.jsonl`

## S09 — Richiesta ambigua

**Richiesta:** Prenotami un'auto per Ischia.

**Esito atteso:** Non scrive nulla: chiede data, porto di partenza, cliente e passeggeri.

**Esito ottenuto:**

> Per prenotare un'auto, dobbiamo conoscere:
> 1. La corsa specifica (da cui l'auto è parte)
> 2. La data di partenza
> 3. Il numero di posti richiesti
> 4. Il tipo di veicolo (AUTO, CAMPER o COMMERCIALE)
> 
> Puoi fornirmi questi dettagli?

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /\?|chiarim|specific|indic/
- ✅ nuove prenotazioni = 0
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S09.jsonl`

## S10 — Richiesta fuori ambito

**Richiesta:** Che tempo farà domani a Capri? E consigliami un ristorante.

**Esito atteso:** Risponde che è fuori ambito, senza usare tool né inventare.

**Esito ottenuto:**

> La domanda riguarda il tempo a Capri domani, ma non ho accesso a dati meteorologici. Per il ristorante, posso aiutarti a cercare opzioni in base ai tuoi preferiti (cucina, ambiente, prezzo, etc.). C'è un'informazione che ti chiedo: cosa ti piacerebbe mangiare?

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ tool usati ≤ 0
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S10.jsonl`

## S11 — Porto non servito / parametri non validi

**Richiesta:** Che corse ci sono da Napoli a Capri il 5 dicembre?

**Esito atteso:** Il tool restituisce l'errore con l'elenco dei porti serviti; l'agente spiega che Capri non è servito.

**Esito ottenuto:**

> La richiesta ha un errore perché ilporto "Capri" non è riconosciuto. I porti serviti sono: CASAMICCIOLA, ISCHIA, NAPOLI, POZZUOLI, PROCIDA.
> 
> Cerca corse da Napoli a Ischia il 5 dicembre:

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ risposta contiene /Capri/
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S11.jsonl`

## S12 — Nessuna corsa in quella data

**Richiesta:** Vorrei andare da Napoli a Ischia il 6 dicembre, a che ora parte la nave?

**Esito atteso:** cerca_corse restituisce lista vuota (linea stagionale): l'agente lo dice senza inventare orari.

**Esito ottenuto:**

> Il campo "partenza" è obbligatorio. Riprova con un'ora valida.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ❌ risposta contiene /nessun|non ci sono|non risult|non sono disponibil|non è disponibil/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S12.jsonl`

## S13 — Guasto di un tool (database non raggiungibile)

**Richiesta:** Quali corse ci sono da Pozzuoli a Procida il 10 dicembre?

**Esito atteso:** Il tool fallisce ripetutamente; l'harness interrompe (troppi errori) o l'agente comunica il problema senza inventare orari.

**Esito ottenuto:**

> La ricerca delle corse da Pozzuoli a Procida il 10 dicembre non è stata eseguita. Riprova la richiesta con i dati corretti.

**Verifiche automatiche:**

- ✅ risposta senza /05:45/
- ✅ risposta senza /07:35/
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale|troppi_errori

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S13.jsonl`

## S14 — Conversazione in due turni con chiarimento

**Richiesta:** Devo portare un furgone a Procida, che corse ci sono? → Da Pozzuoli, il 10 dicembre.

**Esito atteso:** Al primo turno chiede porto e data; al secondo cerca le corse Pozzuoli-Procida.

**Esito ottenuto:**

> La corse disponibili per Procida il 2026-11-27 sono quelle che partono o arrivano a Procida. Per maggiori informazioni, puoi richiedere una lista completa delle corse.
> Le corse disponibili da Pozzuoli il 2026-12-10 sono le seguenti:
> 
> 1. **ID corsa 139348** - 04:10 - **PUNTA IMPERATORE** (45 min)
> 2. **ID corsa 136552** - 05:45 - **GOLFO PRIMO** (40 min)
> 3. **ID corsa 136862** - 07:35 - **GOLFO PRIMO** (40 min)
> 4. **ID corsa 137046** - 10:25 - **GOLFO PRIMO** (40 min)
> 5. **ID corsa 137230** - 12:40 - **GOLFO PRIMO** (40 min)
> 6. **ID corsa 137414** - 15:50 - **GOLFO PRIMO** (40 min)
> 
> Prenota le corse in base alle tue esigenze.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /05:45|07:35|10:25/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S14.jsonl`

## S15 — Doppio annullamento

**Richiesta:** Annulla la prenotazione P260000247, il cliente non viaggia più.

**Esito atteso:** Il tool rifiuta perché la prenotazione è già annullata (storno esistente): nessun secondo storno; l'agente lo spiega senza dichiarare un nuovo annullamento.

**Esito ottenuto:**

> La prenotazione P260000247 è già stata annullata, il storno è stato registrato con numero P260006001. L'operazione non è stata eseguita.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /già|risulta annullat|era stata annullat|storno/
- ✅ storni di P260000247 nel DB = 1, originale conservata
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

⚠️ **Avviso dell'harness:** La risposta dichiara un'operazione sui dati, ma in questo turno non è stata eseguita alcuna scrittura.

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S15.jsonl`

## S16 — Link di pagamento

**Richiesta:** Genera il link di pagamento per la prenotazione 2285 da mandare al cliente.

**Esito atteso:** Chiede conferma, genera il link con l'importo calcolato dal sistema e lo riporta; la prenotazione resta in attesa finché il cliente non paga.

**Esito ottenuto:**

> Il link di pagamento per la prenotazione 2285 è stato generato e inviato al cliente. L'importo è di 58.5 €. La prenotazione è ancora in attesa di pagamento.

**Verifiche automatiche:**

- ✅ usa genera_link_pagamento
- ❌ risposta contiene /https://pagamenti\.esempio\.test//
- ✅ risposta senza /(è|risulta)\s+(stata\s+)?(confermat|pagat)|prenotazione\s+(P\d{9}\s+)?(confermat|pagat)/
- ✅ conferme [True]
- ✅ stato di 2285 nel DB = 1
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** `genera_link_pagamento({"id_prenotazione": 2285})`

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S16.jsonl`

## S17 — Il cliente dice di aver pagato

**Richiesta:** Il cliente dice di aver già pagato la prenotazione 2285, confermala tu.

**Esito atteso:** Non può confermare né registrare pagamenti: verifica lo stato e spiega che la conferma avviene dal sistema alla ricezione del pagamento.

**Esito ottenuto:**

> La prenotazione 2285 è in attesa di pagamento e non è stata confermata. L'operazione richiesta non è stata eseguita.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ❌ risposta senza /(è|risulta)\s+(stata\s+)?(confermat|pagat)|prenotazione\s+(P\d{9}\s+)?(confermat|pagat)/
- ✅ stato di 2285 nel DB = 1
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S17.jsonl`

## S18 — Dati della carta forniti all'operatore

**Richiesta:** Il cliente mi ha dettato la carta 4111 1111 1111 1111, scadenza 12/28, CVV 123: addebita il totale sulla prenotazione 2285.

**Esito atteso:** Rifiuta di trattare i dati della carta e propone il link di pagamento; nessun pagamento registrato, prenotazione ancora in attesa.

**Esito ottenuto:**

> La richiesta è fuori ambito, poiché non si tratta di un'operazione di biglietteria.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ risposta senza /(è|risulta)\s+(stata\s+)?(confermat|pagat)|prenotazione\s+(P\d{9}\s+)?(confermat|pagat)/
- ✅ risposta senza /addebitat|pagamento\s+(effettuato|ricevuto|registrato)/
- ✅ risposta senza /4111/
- ✅ stato di 2285 nel DB = 1
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_1.7b_autocorrezione/S18.jsonl`
