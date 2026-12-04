# Diagrammi UML ed ER

Sorgenti Mermaid (resi da GitHub). Le immagini per la relazione sono in questa cartella (`1-casi-uso.svg`,
`2-classi.svg`, `3-sequenza-prenotazione.svg`, `4-er.svg`, `5-sequenza-annullamento.svg`, `6-sequenza-pagamento.svg`), generate con
`npx -y @mermaid-js/mermaid-cli@11.4.2 -i docs/diagrammi/diagrammi.md -o docs/diagrammi/d.svg -b white` e rinominate.

## 1. Casi d'uso

Attori: l'**operatore** di back-office (umano), il **modello linguistico** (attore secondario, propone le azioni), il
**database della biglietteria** (sistema esterno) e il **gateway di pagamento** (sistema esterno, simulato), con cui
interagisce il **cliente**. Le operazioni di scrittura includono sempre la conferma dell'operatore.

```mermaid
flowchart LR
    OP([👤 Operatore back-office])
    LLM([🤖 Modello linguistico])
    DB[(Base dati biglietteria)]
    GW[[Gateway di pagamento]]
    CL([👤 Cliente])

    subgraph Sistema["Assistente agentico — harness + server MCP"]
        UC1(Consultare orari delle corse)
        UC2(Verificare disponibilità posti)
        UC3(Calcolare un preventivo)
        UC4(Cercare un cliente)
        UC5(Consultare una prenotazione)
        UC6(Registrare una prenotazione)
        UC7(Annullare una prenotazione — storno contabile)
        UC8(Confermare o negare un'operazione)
        UC9(Chiedere chiarimenti)
        UC10(Generare il link di pagamento)
    end
    UC11(Pagare e confermare la prenotazione — sistema, non l'agente)

    OP --- UC1 & UC2 & UC3 & UC5 & UC6 & UC7 & UC10
    UC10 -. include .-> UC8
    CL --- UC11
    UC11 --- GW
    GW --- DB
    UC6 -. include .-> UC3
    UC6 -. include .-> UC2
    UC6 -. include .-> UC4
    UC6 -. include .-> UC8
    UC7 -. include .-> UC8
    UC9 -. estende .-> UC6
    UC8 --- OP
    LLM --- Sistema
    Sistema --- DB
```

## 2. Classi

Tre livelli indipendenti: **dominio** (regole di business, nessuna dipendenza da MCP o dal modello), **server MCP**
(espone il dominio come tool con schema e annotazioni), **harness** (ciclo agentico, conferme, log, fornitori del modello).

```mermaid
classDiagram
    direction LR

    namespace Dominio {
        class Biglietteria {
            -percorso_db: Path
            -_transazione() BEGIN IMMEDIATE … COMMIT/ROLLBACK
            +porti() dict
            +cerca_corse(partenza, arrivo, data, dalle) list~Corsa~
            +disponibilita(id_corsa) list~Sezione~
            +biglietti_vendibili(id_corsa, tariffa) list~BigliettoVendibile~
            +preventivo(id_corsa, righe, tariffa) Preventivo
            +cerca_clienti(testo) list~Cliente~
            +dettaglio_prenotazione(numero) Prenotazione
            +crea_prenotazione(id_corsa, id_cliente, righe, tariffa) Prenotazione
            +genera_link_pagamento(id_prenotazione) LinkPagamento
            +annulla_prenotazione(numero) Prenotazione
            +notifica_pagamento(codice, esito, importo) EsitoNotifica
            +scadi_pagamenti() int
        }
        class GatewaySimulato {
            +paga(link, importo, riuscito) EsitoNotifica
        }
        class LinkPagamento {
            +id_prenotazione: int
            +importo: float
            +link: str
            +scadenza: str
        }
        class Pagamento {
            +stato: str
            +importo: float
            +link: str?
            +scadenza: str?
        }
        class RiepilogoIva {
            +aliquota: int
            +lordo: float
            +imponibile: float
            +imposta: float
        }
        class ErroreDominio
        class Corsa {
            +id_corsa: int
            +data: str
            +ora: str
            +tratta: str
            +nave: str
            +stato: str
        }
        class Sezione {
            +sezione: str
            +capacita: int?
            +occupati: float
            +liberi: float?
        }
        class Preventivo {
            +id_corsa: int
            +tariffa: str
            +righe: list~RigaPreventivo~
            +totale: float
            +riepilogo_iva: list~RiepilogoIva~
        }
        class Prenotazione {
            +id_prenotazione: int
            +numero: str?
            +stato: str
            +cliente: str
            +corse: list~Corsa~
            +totale: float
            +pagato: float
            +pagamento: Pagamento
            +annullamento: Storno?
            +prenotazione_originale: str?
        }
        class Storno {
            +numero: str
            +data: str
            +importo: float
            +penale: float
            +da_restituire: float
            +rimborso: str
            +rimborsato: float
        }
    }

    namespace ServerMCP {
        class MCPServer {
            <<golfo-biglietteria>>
            6 tool di lettura (read_only_hint)
            3 tool di scrittura (conferma obbligatoria)
            nessun tool di pagamento o conferma
        }
    }

    namespace Harness {
        class Agente {
            -messaggi: list~Messaggio~
            -tools: list~DefinizioneTool~
            -scrittura: set~str~
            -scritture_eseguite: set~str~
            -max_iterazioni: int
            -max_errori: int
            +prepara()
            +esegui(richiesta) EsitoAgente
        }
        class FornitoreModello {
            <<abstract>>
            +nome: str
            +genera(messaggi, tools) RispostaModello
        }
        class OllamaFornitore
        class OpenAICompatibileFornitore
        class FintoFornitore
        class Registro {
            +scrivi(tipo, dati)
            +di_tipo(tipo) list
        }
        class EsitoAgente {
            +risposta: str
            +motivo_arresto: str
            +iterazioni: int
            +token_ingresso: int
            +token_uscita: int
        }
    }

    Biglietteria ..> ErroreDominio : solleva
    Biglietteria ..> Corsa
    Biglietteria ..> Sezione
    Biglietteria ..> Preventivo
    Biglietteria ..> Prenotazione
    Prenotazione o-- Storno
    Prenotazione o-- Pagamento
    Preventivo o-- RiepilogoIva
    Biglietteria ..> LinkPagamento
    GatewaySimulato --> Biglietteria : notifica (non esposto via MCP)
    MCPServer --> Biglietteria : delega
    Agente --> FornitoreModello : usa
    Agente --> MCPServer : client MCP
    Agente --> Registro : log JSONL
    Agente ..> EsitoAgente : produce
    FornitoreModello <|-- OllamaFornitore
    FornitoreModello <|-- OpenAICompatibileFornitore
    FornitoreModello <|-- FintoFornitore
```

## 3. Sequenza — registrazione di una prenotazione con conferma dell'operatore

```mermaid
sequenceDiagram
    autonumber
    actor OP as Operatore
    participant H as Harness (Agente)
    participant M as Modello
    participant S as Server MCP
    participant D as Dominio + DB

    OP->>H: "Prenota 2 adulti per Leone e figli, Pozzuoli-Ischia 12/12 ore 13:30"
    H->>S: list_tools()
    S-->>H: 9 tool (+ annotazioni read_only / destructive / idempotent)
    loop fino a risposta finale (max 12 passi, max 3 errori consecutivi, max 2 autocorrezioni)
        H->>M: messaggi + definizioni dei tool
        M-->>H: richiesta di tool (es. cerca_cliente, cerca_corse, disponibilita_corsa, calcola_preventivo)
        H->>S: call_tool(nome, argomenti)
        S->>D: Biglietteria.metodo(...)
        D-->>S: risultato validato (pydantic) o ErroreDominio
        S-->>H: structured_content o ToolError
        H->>H: registra tool_invocato nel log
    end
    M-->>H: crea_prenotazione(id_corsa, id_cliente, righe)
    Note over H: tool non di sola lettura → conferma obbligatoria sui parametri esatti (copia + impronta nel log)
    H->>OP: "Confermi crea_prenotazione(...)? [s/N]"
    alt conferma concessa
        OP-->>H: sì
        H->>S: call_tool("crea_prenotazione", ...)
        S->>D: in un'unica transazione: verifica listino, IVA e capacità, scrive prenotazione (stato 1, senza numero) + righe
        D-->>H: Prenotazione in attesa di pagamento (id)
        H->>M: risultato
        M-->>H: risposta finale: registrata in attesa di pagamento, totale, prossimo passo il link (vedi §6)
    else conferma negata
        OP-->>H: no
        H->>M: "OPERAZIONE NON ESEGUITA: non riprovare"
        M-->>H: risposta finale: prenotazione non registrata
    end
    H-->>OP: risposta + operazioni realmente eseguite + avvisi di coerenza (log JSONL con token e durate)
```

## 4. Modello ER (sottoinsieme usato dal prototipo)

Struttura identica alla biglietteria reale (32 tabelle, nessuna chiave esterna dichiarata: le relazioni sono logiche e
garantite dall'applicazione). Sono mostrate le entità toccate dai tool; le tabelle `*_testi` (traduzioni) sono omesse. Il prezzo non sta nel
listino ma nella sua versione storicizzata (`listini_dettaglio_log`): ogni riga di prenotazione punta alla versione di
prezzo applicata (`id_log`), così una variazione di listino non altera le vendite già registrate.

L'annullamento non modifica né cancella la prenotazione: si registra una prenotazione di storno collegata
(`id_prenotazione_master`) con le stesse righe a quantità negativa e causale di annullamento (`id_causale` = 2); ogni
riga originale punta alla riga che la storna (`id_dettaglio_slave`). Se la prenotazione era pagata, lo storno ha un
pagamento di importo negativo (pagato meno la penale); `importo_rimborsato` registra il rimborso effettivo, che è
un'operazione separata. Le righe di penale (biglietto penale del listino di sistema, collegate con `id_riga_master`)
sono calcolate dai parametri della tratta (`tratte_parametri_annullamento`). L'aliquota di ogni biglietto su ogni tratta
è in `biglietti_tratte_ive`. Una prenotazione in attesa di pagamento ha `stato` = 1 e `numero` nullo; il pagamento online
ha `stato` 1 (in attesa), 0 (ricevuto) o 2 (fallito, scaduto, annullato) e il codice del link in `paymentId`.

```mermaid
erDiagram
    PORTI ||--o{ TRATTE : "partenza / arrivo"
    TRATTE ||--o{ TRATTE_NAVI : ""
    NAVI ||--o{ TRATTE_NAVI : ""
    TRATTE ||--o{ CORSE : ""
    NAVI ||--o{ NAVI_CONFIGURAZIONI : ""
    NAVI_CONFIGURAZIONI ||--o{ CORSE : "configurazione"
    NAVI_CONFIGURAZIONI ||--o{ NAVI_CONFIGURAZIONI_SEZIONI : ""
    NAVI_SEZIONI ||--o{ NAVI_CONFIGURAZIONI_SEZIONI : ""
    NAVI_CONFIGURAZIONI_SEZIONI ||--o{ NAVI_CONFIGURAZIONI_SEZIONI_BIGLIETTI : ""
    BIGLIETTI ||--o{ NAVI_CONFIGURAZIONI_SEZIONI_BIGLIETTI : "occupa sezione"
    PASSEGGERI_TIPOLOGIE ||--o{ BIGLIETTI : ""
    STAGIONI ||--o{ LISTINI_CODICI : ""
    LISTINI_CODICI ||--o{ CORSE : "listino"
    LISTINI_CODICI ||--o{ LISTINI_DETTAGLIO : ""
    BIGLIETTI ||--o{ LISTINI_DETTAGLIO : ""
    TARIFFE ||--o{ LISTINI_DETTAGLIO : ""
    CLIENTI ||--o{ PRENOTAZIONI : ""
    PRENOTAZIONI |o--o| PRENOTAZIONI : "storno di (id_prenotazione_master)"
    PRENOTAZIONI ||--|{ PRENOTAZIONI_DETTAGLIO : "righe"
    PRENOTAZIONI_DETTAGLIO |o--o| PRENOTAZIONI_DETTAGLIO : "stornata da (id_dettaglio_slave)"
    PRENOTAZIONI_DETTAGLIO |o--o{ PRENOTAZIONI_DETTAGLIO : "penale di (id_riga_master)"
    CORSE ||--o{ PRENOTAZIONI_DETTAGLIO : ""
    LISTINI_DETTAGLIO ||--|{ LISTINI_DETTAGLIO_LOG : "versioni di prezzo"
    LISTINI_DETTAGLIO_LOG ||--o{ PRENOTAZIONI_DETTAGLIO : "prezzo applicato"
    IVE ||--o{ PRENOTAZIONI_DETTAGLIO : ""
    BIGLIETTI ||--o{ BIGLIETTI_TRATTE_IVE : "aliquota per tratta"
    TRATTE ||--o{ BIGLIETTI_TRATTE_IVE : ""
    IVE ||--o{ BIGLIETTI_TRATTE_IVE : ""
    TRATTE ||--o{ TRATTE_PARAMETRI_ANNULLAMENTO : "penali"
    TARGHE |o--o{ PRENOTAZIONI_DETTAGLIO : "veicolo"
    PRENOTAZIONI ||--o{ PRENOTAZIONI_PAGAMENTI : ""
    PAGAMENTI_MODALITA ||--o{ PRENOTAZIONI_PAGAMENTI : ""
    PRENOTAZIONI |o--o| MOVIMENTI_BIGLIETTI : "emissione"
    MOVIMENTI_BIGLIETTI ||--|{ MOVIMENTI_BIGLIETTI_DETTAGLI : ""
    MOVIMENTI_BIGLIETTI ||--o{ MOVIMENTI_BIGLIETTI_PAGAMENTI : ""
    CORSE ||--o{ MOVIMENTI_BIGLIETTI_DETTAGLI : ""
    LISTINI_DETTAGLIO_LOG ||--o{ MOVIMENTI_BIGLIETTI_DETTAGLI : ""

    PORTI { int id_porto PK }
    TRATTE { int id_tratta PK
             int id_porto_partenza FK
             int id_porto_arrivo FK }
    NAVI { int id_nave PK }
    CORSE { int id_corsa PK
            int id_tratta FK
            int id_configurazione FK
            int id_listino FK
            date partenza_data
            datetime deleted_at }
    NAVI_CONFIGURAZIONI_SEZIONI { int id_ncs PK
                                  int id_configurazione FK
                                  int id_sezione FK
                                  int capacita }
    BIGLIETTI { int id_biglietto PK
                int id_tipologia_passeggero FK
                string codice }
    LISTINI_DETTAGLIO { int id_dettaglio PK
                        int id_listino FK
                        int id_biglietto FK
                        int id_tariffa FK
                        int id_log FK }
    LISTINI_DETTAGLIO_LOG { int id_log PK
                            int id_dettaglio FK
                            decimal prezzo }
    CLIENTI { int id_cliente PK
              string ragione_sociale }
    PRENOTAZIONI { int id_prenotazione PK
                   string numero UK
                   int id_cliente FK
                   int id_movimento FK
                   int id_prenotazione_master FK
                   int stato
                   datetime deleted_at }
    PRENOTAZIONI_DETTAGLIO { int id_dettaglio PK
                             int id_prenotazione FK
                             int id_corsa FK
                             int id_log FK
                             int id_iva FK
                             int id_targa FK
                             int id_causale
                             int id_dettaglio_slave FK
                             int id_riga_master
                             string flag_ar
                             int quantita
                             decimal prezzo }
    PRENOTAZIONI_PAGAMENTI { string id_transazione PK
                             int id_prenotazione FK
                             int id_modalita FK
                             decimal prezzo
                             decimal importo_rimborsato
                             int stato
                             string paymentId
                             string bankId
                             string risposta }
    BIGLIETTI_TRATTE_IVE { int id_biglietto FK
                           int id_tratta FK
                           int id_iva FK }
    TRATTE_PARAMETRI_ANNULLAMENTO { int id_tratta FK
                                    int a
                                    decimal percentuale }
    MOVIMENTI_BIGLIETTI { int id_movimento PK
                          int id_prenotazione FK
                          string numero }
```

## 5. Sequenza — annullamento contabile (storno)

```mermaid
sequenceDiagram
    autonumber
    actor OP as Operatore
    participant H as Harness (Agente)
    participant M as Modello
    participant S as Server MCP
    participant D as Dominio + DB

    OP->>H: "Il cliente annulla la prenotazione P260000002"
    H->>M: messaggi + definizioni dei tool
    M-->>H: annulla_prenotazione(numero="P260000002")
    Note over H: scrittura già eseguita con gli stessi parametri? → rifiutata senza chiedere
    H->>OP: "Confermi annulla_prenotazione({numero: P260000002})? [s/N]"
    OP-->>H: sì (conferma registrata con l'impronta della chiamata)
    H->>S: call_tool("annulla_prenotazione", parametri confermati)
    S->>D: Biglietteria.annulla_prenotazione
    Note over D: BEGIN IMMEDIATE
    D->>D: controlli: esiste, non è uno storno, non già annullata, non emessa (se in attesa e non pagata: ritiro, fine)
    D->>D: INSERT prenotazione di storno (id_prenotazione_master = originale)
    D->>D: INSERT righe con quantità negativa, causale 2, stessi id_log / prezzo / id_iva
    D->>D: UPDATE righe originali: id_dettaglio_slave → riga di storno (solo se ancora NULL)
    D->>D: INSERT righe di penale: percentuale della tratta per le ore alla partenza (0 se corsa sospesa)
    D->>D: se pagata: INSERT pagamento negativo = pagato − penale, stessa modalità (importo_rimborsato = 0)
    Note over D: COMMIT (ROLLBACK di tutto in caso di errore)
    D-->>S: Prenotazione(stato "annullata", annullamento = Storno)
    S-->>H: structured_content
    H->>H: registra la scrittura eseguita (dal risultato del server, non dal testo del modello)
    H->>M: risultato
    M-->>H: risposta finale
    H->>H: verifica_risposta: l'operazione dichiarata corrisponde a quella eseguita?
    H-->>OP: risposta + "Operazioni sui dati eseguite: annulla_prenotazione(...)"
```

## 6. Sequenza — prenotazione, link di pagamento e conferma automatica

L'agente registra la prenotazione e genera il link – il pagamento avviene tra cliente e gateway, e la conferma la esegue
il gestionale alla notifica. Nessun tool permette all'agente di registrare un pagamento o di confermare.

```mermaid
sequenceDiagram
    autonumber
    actor OP as Operatore
    participant H as Harness + Modello
    participant S as Server MCP
    participant D as Dominio + DB
    participant G as Gateway (simulato)
    actor C as Cliente

    OP->>H: "Prenota 2 adulti per il cliente X sulla corsa del 12/12"
    H->>S: cerca_corse, biglietti_vendibili, disponibilita_corsa, calcola_preventivo, cerca_cliente
    S-->>H: corse, prezzi IVA inclusa con riepilogo per aliquota, posti
    H->>OP: conferma di crea_prenotazione(...)? [s/N]
    OP-->>H: sì
    H->>S: crea_prenotazione
    S->>D: verifica listino, IVA della tratta, capienza – INSERT stato 1, numero NULL
    D-->>H: in attesa di pagamento (id), nessun posto occupato
    H->>OP: conferma di genera_link_pagamento(id)? [s/N]
    OP-->>H: sì
    H->>S: genera_link_pagamento(id)
    S->>D: importo = totale delle righe – pagamento online stato 1, scadenza 60 min (link valido già esistente → stesso link)
    D-->>H: link, importo, scadenza
    H-->>OP: link da inviare al cliente – prenotazione NON ancora confermata
    OP->>C: invio del link
    C->>G: pagamento sulla pagina del gateway (dati della carta solo qui)
    G->>D: notifica server-to-server (codice, esito, importo)
    alt già ricevuto
        D-->>G: duplicato, nessun effetto
    else esito negativo
        D->>D: pagamento stato 2 "fallito" – prenotazione resta in attesa
    else importo diverso
        D->>D: pagamento stato 2 "anomalia" – verifica della biglietteria
    else pagato
        D->>D: BEGIN IMMEDIATE: pagamento stato 0 – ricontrollo capienza
        alt posti disponibili
            D->>D: assegna numero P26…, stato 0 (confermata) – COMMIT
        else posti esauriti / prenotazione ritirata
            D->>D: pagamento ricevuto, nessuna conferma: da gestire in biglietteria (rimborso)
        end
    end
    Note over D: job periodico: link non pagati oltre la scadenza → pagamento stato 2 "scaduto"
    OP->>H: "La prenotazione è confermata?"
    H->>S: dettaglio_prenotazione(id)
    S-->>H: stato e pagamento letti dal DB
    Note over H: verifica_risposta: "confermata/pagata" solo se un risultato del backend lo attesta
```
