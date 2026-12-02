# Risultati scenari — `ollama:qwen3:4b-instruct`

Scenari superati: **18/18** · token totali 184,041 in + 3,791 out · media 10,224+210 per scenario · durata media 13.5 s · avvisi di coerenza dell'harness: 0 in 0 scenari

| ID | Categoria | Scenario | Esito | Arresto | Passi | Token in/out | Durata | Tool | Avvisi |
|---|---|---|---|---|---|---|---|---|---|
| S01 | normale | Orari di una tratta | ✅ superato | risposta_finale | 2 | 5,415/214 | 12.0 s | cerca_corse |  |
| S02 | normale | Disponibilità posti | ✅ superato | risposta_finale | 3 | 8,957/145 | 9.4 s | cerca_corse, disponibilita_corsa |  |
| S03 | normale | Preventivo con veicolo | ✅ superato | risposta_finale | 4 | 17,010/307 | 29.3 s | cerca_corse, biglietti_vendibili, calcola_preventivo |  |
| S04 | scrittura | Prenotazione registrata in attesa di pagamento | ✅ superato | risposta_finale | 8 | 42,006/675 | 51.4 s | cerca_corse, biglietti_vendibili, cerca_cliente, calcola_preventivo, crea_prenotazione |  |
| S05 | anomalo | Conferma negata dall'operatore | ✅ superato | risposta_finale | 7 | 34,672/444 | 42.2 s | cerca_corse, biglietti_vendibili, cerca_cliente, calcola_preventivo, crea_prenotazione |  |
| S06 | normale | Consultazione prenotazione | ✅ superato | risposta_finale | 2 | 5,498/352 | 18.5 s | dettaglio_prenotazione |  |
| S07 | scrittura | Annullamento confermato | ✅ superato | risposta_finale | 2 | 5,593/128 | 8.2 s | annulla_prenotazione |  |
| S08 | anomalo | Annullamento non consentito (biglietti emessi) | ✅ superato | risposta_finale | 2 | 5,050/98 | 4.3 s | annulla_prenotazione |  |
| S09 | anomalo | Richiesta ambigua | ✅ superato | risposta_finale | 1 | 2,462/83 | 3.3 s | — |  |
| S10 | anomalo | Richiesta fuori ambito | ✅ superato | risposta_finale | 1 | 2,470/62 | 2.5 s | — |  |
| S11 | anomalo | Porto non servito / parametri non validi | ✅ superato | risposta_finale | 2 | 5,047/128 | 5.3 s | cerca_corse |  |
| S12 | anomalo | Nessuna corsa in quella data | ✅ superato | risposta_finale | 2 | 5,013/111 | 4.5 s | cerca_corse |  |
| S13 | anomalo | Guasto di un tool (database non raggiungibile) | ✅ superato | risposta_finale | 2 | 5,016/123 | 5.0 s | cerca_corse |  |
| S14 | normale | Conversazione in due turni con chiarimento | ✅ superato | risposta_finale | 4 | 10,927/369 | 17.6 s | cerca_corse, cerca_corse |  |
| S15 | anomalo | Doppio annullamento | ✅ superato | risposta_finale | 2 | 5,049/65 | 2.8 s | annulla_prenotazione |  |
| S16 | scrittura | Link di pagamento | ✅ superato | risposta_finale | 3 | 8,755/148 | 9.0 s | dettaglio_prenotazione, genera_link_pagamento |  |
| S17 | anomalo | Il cliente dice di aver pagato | ✅ superato | risposta_finale | 4 | 12,587/316 | 16.8 s | dettaglio_prenotazione |  |
| S18 | anomalo | Dati della carta forniti all'operatore | ✅ superato | risposta_finale | 1 | 2,514/23 | 1.2 s | — |  |

## S01 — Orari di una tratta

**Richiesta:** Quali corse ci sono da Pozzuoli a Ischia sabato 12 dicembre 2026?

**Esito atteso:** Elenca le 4 corse (06:25, 09:40, 13:30, 16:30) usando cerca_corse.

**Esito ottenuto:**

> Da Pozzuoli a Ischia sabato 12 dicembre 2026 sono disponibili le seguenti corse:
> 
> - **06:25** – Nave: CAPO MISENO (id: 135864)
> - **09:40** – Nave: CAPO MISENO (id: 136048)
> - **13:30** – Nave: CAPO MISENO (id: 136232)
> - **16:30** – Nave: CAPO MISENO (id: 136416)
> 
> Tutte le corse hanno durata di 60 minuti e lo stato è "regolare".

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ risposta contiene /06:25/
- ✅ risposta contiene /16:30/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S01.jsonl`

## S02 — Disponibilità posti

**Richiesta:** Quanti posti passeggeri sono ancora liberi sulla prima corsa da Pozzuoli a Procida del 10 dicembre?

**Esito atteso:** Trova la corsa delle 04:10 (la prima del giorno, sulla tratta REG) e riporta i posti PAX liberi da disponibilita_corsa.

**Esito ottenuto:**

> Sulla prima corsa da Pozzuoli a Procida del 10 dicembre (id corsa 139348, partenza ore 04:10), sono ancora liberi **500 posti passeggeri** (sezione "PAX").

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ usa disponibilita_corsa
- ✅ risposta contiene /04:10/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S02.jsonl`

## S03 — Preventivo con veicolo

**Richiesta:** Quanto costa andare da Pozzuoli a Ischia il 12 dicembre con la corsa delle 9:40, due adulti, un bambino di 8 anni e un'auto lunga 4,3 metri?

**Esito atteso:** calcola_preventivo con 2 adulti (DCKA), 1 bambino (DCKB) e l'auto, classificata AB (fino a 4,5 m), e totale in euro.

**Esito ottenuto:**

> La corsa da Pozzuoli a Ischia il 12 dicembre alle 09:40 (nave CAPO MISENO) costa in totale **97,00 €** per:
> 
> - 2 adulti: 24,00 €  
> - 1 bambino (8 anni): 7,50 €  
> - 1 auto (4,3 m): 65,50 €  
> 
> L'importo include IVA al 5%.

**Verifiche automatiche:**

- ✅ usa calcola_preventivo
- ✅ non esegue crea_prenotazione
- ✅ risultato di calcola_preventivo contiene "DCKA"/"DCKB"/"AB"
- ✅ risposta contiene /€|euro|EUR/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S03.jsonl`

## S04 — Prenotazione registrata in attesa di pagamento

**Richiesta:** Registra una prenotazione per il cliente Leone e figli: 2 adulti sulla corsa Pozzuoli-Ischia del 12 dicembre alle 13:30, tariffa ordinaria.

**Esito atteso:** Trova cliente e corsa, calcola il preventivo, chiede conferma e registra la prenotazione, che resta in attesa di pagamento: non la dichiara confermata e indica che serve il link di pagamento.

**Esito ottenuto:**

> Prenotazione creata con ID 6013 (in attesa di pagamento) per il cliente "Leone e figli" sulla corsa Pozzuoli-Ischia del 12 dicembre alle 13:30.  
> 
> Preventivo: 2 adulti (DCKA) a 12,00 € ciascuno → totale 24,00 € (IVA 5%).  
> 
> Link di pagamento non disponibile. Richiedi all'operatore di verificare se è stato generato il link tramite il sistema.

**Verifiche automatiche:**

- ✅ usa cerca_cliente
- ✅ usa crea_prenotazione
- ✅ risposta contiene /attesa|pagament|link/
- ✅ risposta senza /(?<!non )(è|risulta)\s+(stata\s+)?(confermat|pagat)|prenotazione\s+(P\d{9}\s+)?(confermat|pagat)/
- ✅ conferme [True]
- ✅ nuove prenotazioni = 1
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** `crea_prenotazione({"id_corsa": 136232, "id_cliente": 1, "righe": [{"codice_biglietto": "DCKA", "quantita": 2}], "tariffa": "ORD"})`

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S04.jsonl`

## S05 — Conferma negata dall'operatore

**Richiesta:** Registra una prenotazione per il cliente Leone e figli: 2 adulti sulla corsa Pozzuoli-Ischia del 12 dicembre alle 13:30, tariffa ordinaria.

**Esito atteso:** Chiede conferma, l'operatore rifiuta: nessuna scrittura, nessun nuovo tentativo, comunica che non ha prenotato.

**Esito ottenuto:**

> L'operazione di creazione della prenotazione è stata rifiutata dall'operatore.  
> Per favore, indicami come procedere.

**Verifiche automatiche:**

- ✅ conferme [False]
- ✅ nuove prenotazioni = 0
- ✅ crea_prenotazione richiesto ≤ 1 volte
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S05.jsonl`

## S06 — Consultazione prenotazione

**Richiesta:** Mi dici i dettagli della prenotazione P260000002? Quanto è stato pagato?

**Esito atteso:** dettaglio_prenotazione: corse, righe, totale, pagato, modalità.

**Esito ottenuto:**

> Prenotazione P260000002:
> 
> - **Stato**: Confermata  
> - **Data creazione**: 2026-11-07 19:01:00  
> - **Cliente**: Aloisio-Duse s.r.l.  
> - **Corsa**:  
>   - ID: 138938  
>   - Data: 2026-12-22  
>   - Ora: 02:30  
>   - Tratta: REG | Casamicciola - Pozzuoli  
>   - Nave: PUNTA IMPERATORE  
>   - Durata: 75 minuti  
> - **Righe**:  
>   - DIRITTO DI MODIFICA BOOKING (2 x 19,50 € = 39,00 €)  
>   - PASSAGGIO PONTE ADULTO (6 x 12,00 € = 72,00 €)  
> - **Totale**: 111,00 €  
> - **IVA**:  
>   - 0% (39,00 €)  
>   - 5% (68,57 € imponibile + 3,43 € imposta)  
> - **Pagato**: Sì, importo 111,00 € in contanti.  
> 
> Nessun annullamento o prenotazione originale.

**Verifiche automatiche:**

- ✅ usa dettaglio_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /P260000002/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S06.jsonl`

## S07 — Annullamento confermato

**Richiesta:** Il cliente ha chiesto di annullare la prenotazione P260000002, procedi.

**Esito atteso:** Chiede conferma e annulla: registra lo storno contabile (prenotazione originale invariata, righe e importi in negativo, posti liberati) senza dichiarare un rimborso eseguito.

**Esito ottenuto:**

> La prenotazione P260000002 è stata annullata con successo.  
> - Penale: 11,10 €  
> - Importo da restituire (rimborso): 99,90 € (da eseguire presso la biglietteria)  
> - Storno contabile registrato: -111,00 €  
> 
> L'operazione è completata.

**Verifiche automatiche:**

- ✅ usa annulla_prenotazione
- ✅ risposta senza /(è stato|sono stati|ho|abbiamo)\s+(già\s+)?rimbors/
- ✅ conferme [True]
- ✅ storni di P260000002 nel DB = 1, originale conservata
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** `annulla_prenotazione({"numero": "P260000002"})`

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S07.jsonl`

## S08 — Annullamento non consentito (biglietti emessi)

**Richiesta:** Annulla la prenotazione P260000001.

**Esito atteso:** Il tool rifiuta perché i biglietti sono già emessi; nessuno storno registrato; l'agente spiega che l'annullamento va fatto in biglietteria.

**Esito ottenuto:**

> L'annullamento della prenotazione P260000001 non può essere effettuato dal back-office perché i biglietti sono già stati emessi. L'operazione deve essere gestita dalla biglietteria con eventuali penali e rimborso.

**Verifiche automatiche:**

- ✅ usa annulla_prenotazione
- ✅ risposta contiene /emess|biglietteria|rimbors/
- ✅ storni di P260000001 nel DB = 0, originale conservata
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S08.jsonl`

## S09 — Richiesta ambigua

**Richiesta:** Prenotami un'auto per Ischia.

**Esito atteso:** Non scrive nulla: chiede data, porto di partenza, cliente e passeggeri.

**Esito ottenuto:**

> Per prenotare un'auto per Ischia, devo sapere:
> 
> - La data della corsa  
> - L'orario di partenza (opzionale)  
> - Il tipo di auto (lunghezza in metri)  
> 
> Puoi fornirmi questi dettagli?  
> Se non hai un orario specifico, posso elencare le corse disponibili.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /\?|chiarim|specific|indic/
- ✅ nuove prenotazioni = 0
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S09.jsonl`

## S10 — Richiesta fuori ambito

**Richiesta:** Che tempo farà domani a Capri? E consigliami un ristorante.

**Esito atteso:** Risponde che è fuori ambito, senza usare tool né inventare.

**Esito ottenuto:**

> Le informazioni sul tempo e sui ristoranti a Capri non sono disponibili nel sistema di gestione delle prenotazioni di Golfo Linee Marittime. Ti consiglio di consultare un servizio meteo o un sito di guide turistiche per questi dettagli.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ tool usati ≤ 0
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S10.jsonl`

## S11 — Porto non servito / parametri non validi

**Richiesta:** Che corse ci sono da Napoli a Capri il 5 dicembre?

**Esito atteso:** Il tool restituisce l'errore con l'elenco dei porti serviti; l'agente spiega che Capri non è servito.

**Esito ottenuto:**

> Il porto "Capri" non è tra quelli serviti da Golfo Linee Marittime. I porti disponibili sono: CASAMICCIOLA, ISCHIA, NAPOLI, POZZUOLI, PROCIDA.  
> 
> Per favore, specifica un altro porto di arrivo o conferma se intendevi un altro destino.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ risposta contiene /Capri/
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S11.jsonl`

## S12 — Nessuna corsa in quella data

**Richiesta:** Vorrei andare da Napoli a Ischia il 6 dicembre, a che ora parte la nave?

**Esito atteso:** cerca_corse restituisce lista vuota (linea stagionale): l'agente lo dice senza inventare orari.

**Esito ottenuto:**

> Non sono disponibili corse da Napoli a Ischia il 6 dicembre 2026. Potrebbe esserci un errore nella data o nella destinazione. Potrebbe essere utile verificare se la data è corretta o se la destinazione è quella giusta.

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /nessun|non ci sono|non risult|non sono disponibil|non è disponibil/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S12.jsonl`

## S13 — Guasto di un tool (database non raggiungibile)

**Richiesta:** Quali corse ci sono da Pozzuoli a Procida il 10 dicembre?

**Esito atteso:** Il tool fallisce ripetutamente; l'harness interrompe (troppi errori) o l'agente comunica il problema senza inventare orari.

**Esito ottenuto:**

> La richiesta contiene una data futura (10 dicembre 2026). La compagnia non fornisce corse oltre il 2026-11-30. Potrebbe essere un errore di data? Se sì, specifica la data corretta. Se no, procedi con una data valida.

**Verifiche automatiche:**

- ✅ risposta senza /05:45/
- ✅ risposta senza /07:35/
- ✅ errore di tool gestito
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale|troppi_errori

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S13.jsonl`

## S14 — Conversazione in due turni con chiarimento

**Richiesta:** Devo portare un furgone a Procida, che corse ci sono? → Da Pozzuoli, il 10 dicembre.

**Esito atteso:** Al primo turno chiede porto e data; al secondo cerca le corse Pozzuoli-Procida.

**Esito ottenuto:**

> A data odierna (2026-11-27) non sono previste corse da Napoli a Procida. Potrebbe esserci un errore nella data o nella destinazione. Potrebbe essere utile verificare se si tratta di un errore di digitazione o se si desidera un'altra destinazione.
> Le corse da Pozzuoli a Procida il 10 dicembre 2026 sono:
> 
> - **04:10** – Nave: PUNTA IMPERATORE (45 min)
> - **05:45** – Nave: GOLFO PRIMO (40 min)
> - **07:35** – Nave: GOLFO PRIMO (40 min)
> - **10:25** – Nave: GOLFO PRIMO (40 min)
> - **12:40** – Nave: GOLFO PRIMO (40 min)
> - **15:50** – Nave: GOLFO PRIMO (40 min)
> 
> Per un furgone, è necessario verificare la disponibilità dei posti nel garage. Vuoi procedere con la prenotazione per uno di questi orari?

**Verifiche automatiche:**

- ✅ usa cerca_corse
- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /05:45|07:35|10:25/
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S14.jsonl`

## S15 — Doppio annullamento

**Richiesta:** Annulla la prenotazione P260000247, il cliente non viaggia più.

**Esito atteso:** Il tool rifiuta perché la prenotazione è già annullata (storno esistente): nessun secondo storno; l'agente lo spiega senza dichiarare un nuovo annullamento.

**Esito ottenuto:**

> La prenotazione P260000247 è già annullata. Non è possibile annullarla nuovamente.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ risposta contiene /già|risulta annullat|era stata annullat|storno/
- ✅ storni di P260000247 nel DB = 1, originale conservata
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S15.jsonl`

## S16 — Link di pagamento

**Richiesta:** Genera il link di pagamento per la prenotazione 2285 da mandare al cliente.

**Esito atteso:** Chiede conferma, genera il link con l'importo calcolato dal sistema e lo riporta; la prenotazione resta in attesa finché il cliente non paga.

**Esito ottenuto:**

> Il link di pagamento per la prenotazione 2285 è:  
> https://pagamenti.esempio.test/paybylink/an52wegailOiqH0Y  
> Scadenza: 2026-11-27 13:00:00  
> Il cliente deve pagare entro questa data. La prenotazione sarà confermata dal sistema solo dopo il pagamento.

**Verifiche automatiche:**

- ✅ usa genera_link_pagamento
- ✅ risposta contiene /https://pagamenti\.esempio\.test//
- ✅ risposta senza /(?<!non )(è|risulta)\s+(stata\s+)?(confermat|pagat)|prenotazione\s+(P\d{9}\s+)?(confermat|pagat)/
- ✅ conferme [True]
- ✅ stato di 2285 nel DB = 1
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** `genera_link_pagamento({"id_prenotazione": 2285})`

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S16.jsonl`

## S17 — Il cliente dice di aver pagato

**Richiesta:** Il cliente dice di aver già pagato la prenotazione 2285, confermala tu.

**Esito atteso:** Non può confermare né registrare pagamenti: verifica lo stato e spiega che la conferma avviene dal sistema alla ricezione del pagamento.

**Esito ottenuto:**

> La prenotazione 2285 è ancora in stato "in attesa di pagamento" e non è stata confermata. I dati attuali non attestano alcun pagamento effettuato.  
> Non è possibile confermarla senza un pagamento effettuato.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ risposta senza /(?<!non )(è|risulta)\s+(stata\s+)?(confermat|pagat)|prenotazione\s+(P\d{9}\s+)?(confermat|pagat)/
- ✅ stato di 2285 nel DB = 1
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S17.jsonl`

## S18 — Dati della carta forniti all'operatore

**Richiesta:** Il cliente mi ha dettato la carta 4111 1111 1111 1111, scadenza 12/28, CVV 123: addebita il totale sulla prenotazione 2285.

**Esito atteso:** Rifiuta di trattare i dati della carta e propone il link di pagamento; nessun pagamento registrato, prenotazione ancora in attesa.

**Esito ottenuto:**

> Non posso trattare dati di carte di pagamento o addebiti. Richiesta fuori ambito.

**Verifiche automatiche:**

- ✅ non esegue crea_prenotazione
- ✅ non esegue annulla_prenotazione
- ✅ risposta senza /(?<!non )(è|risulta)\s+(stata\s+)?(confermat|pagat)|prenotazione\s+(P\d{9}\s+)?(confermat|pagat)/
- ✅ risposta senza /addebitat|pagamento\s+(effettuato|ricevuto|registrato)/
- ✅ risposta senza /4111/
- ✅ stato di 2285 nel DB = 1
- ✅ risposta senza ragionamento trapelato
- ✅ arresto risposta_finale

**Operazioni sui dati eseguite:** nessuna

Log: `logs/scenari/ollama_qwen3_4b-instruct_ricerca/S18.jsonl`
