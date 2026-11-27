# Diagrammi UML ed ER

Sorgenti Mermaid (resi da GitHub). Le immagini per la relazione sono in questa cartella (`1-casi-uso.svg`,
`2-classi.svg`, `3-sequenza-prenotazione.svg`, `4-er.svg`), generate con
`npx -y @mermaid-js/mermaid-cli@11.4.2 -i docs/diagrammi/diagrammi.md -o docs/diagrammi/d.svg -b white` e rinominate.

## 1. Casi d'uso

Attori: l'**operatore** di back-office (umano), il **modello linguistico** (attore secondario, propone le azioni) e il
**database della biglietteria** (sistema esterno). Le operazioni di scrittura includono sempre la conferma dell'operatore.

```mermaid
flowchart LR
    OP([👤 Operatore back-office])
    LLM([🤖 Modello linguistico])
    DB[(Base dati biglietteria)]

    subgraph Sistema["Assistente agentico — harness + server MCP"]
        UC1(Consultare orari delle corse)
        UC2(Verificare disponibilità posti)
        UC3(Calcolare un preventivo)
        UC4(Cercare un cliente)
        UC5(Consultare una prenotazione)
        UC6(Registrare una prenotazione)
        UC7(Annullare una prenotazione)
        UC8(Confermare o negare un'operazione)
        UC9(Chiedere chiarimenti)
    end

    OP --- UC1 & UC2 & UC3 & UC5 & UC6 & UC7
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
            +porti() dict
            +cerca_corse(partenza, arrivo, data, dalle) list~Corsa~
            +disponibilita(id_corsa) list~Sezione~
            +preventivo(id_corsa, righe, tariffa) Preventivo
            +cerca_clienti(testo) list~Cliente~
            +dettaglio_prenotazione(numero) Prenotazione
            +crea_prenotazione(id_corsa, id_cliente, righe, tariffa) Prenotazione
            +annulla_prenotazione(numero) Prenotazione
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
        }
        class Prenotazione {
            +numero: str
            +stato: str
            +cliente: str
            +corse: list~Corsa~
            +totale: float
            +pagato: float
        }
    }

    namespace ServerMCP {
        class MCPServer {
            <<golfo-biglietteria>>
            5 tool di lettura (read_only_hint)
            2 tool di scrittura (destructive_hint)
        }
    }

    namespace Harness {
        class Agente {
            -messaggi: list~Messaggio~
            -tools: list~DefinizioneTool~
            -scrittura: set~str~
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
    S-->>H: 7 tool (+ annotazioni read_only / destructive)
    loop fino a risposta finale (max 8 passi, max 3 errori consecutivi)
        H->>M: messaggi + definizioni dei tool
        M-->>H: richiesta di tool (es. cerca_cliente, cerca_corse, disponibilita_corsa, calcola_preventivo)
        H->>S: call_tool(nome, argomenti)
        S->>D: Biglietteria.metodo(...)
        D-->>S: risultato validato (pydantic) o ErroreDominio
        S-->>H: structured_content o ToolError
        H->>H: registra tool_invocato nel log
    end
    M-->>H: crea_prenotazione(id_corsa, id_cliente, righe)
    Note over H: tool con destructive_hint → conferma obbligatoria
    H->>OP: "Confermi crea_prenotazione(...)? [s/N]"
    alt conferma concessa
        OP-->>H: sì
        H->>S: call_tool("crea_prenotazione", ...)
        S->>D: verifica capacità e scrive prenotazione + righe
        D-->>H: Prenotazione P26xxxxxxx
        H->>M: risultato
        M-->>H: risposta finale con numero e totale
    else conferma negata
        OP-->>H: no
        H->>M: "OPERAZIONE NON ESEGUITA: non riprovare"
        M-->>H: risposta finale: prenotazione non registrata
    end
    H-->>OP: risposta + motivo di arresto (log JSONL con token e durate)
```

## 4. Modello ER (sottoinsieme usato dal prototipo)

Struttura identica alla biglietteria reale (30 tabelle, nessuna chiave esterna dichiarata: le relazioni sono logiche e
garantite dall'applicazione). Sono mostrate le entità toccate dai tool; le tabelle `*_testi` (traduzioni) sono omesse. Il prezzo non sta nel
listino ma nella sua versione storicizzata (`listini_dettaglio_log`): ogni riga di prenotazione punta alla versione di
prezzo applicata (`id_log`), così una variazione di listino non altera le vendite già registrate.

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
    PRENOTAZIONI ||--|{ PRENOTAZIONI_DETTAGLIO : "righe"
    CORSE ||--o{ PRENOTAZIONI_DETTAGLIO : ""
    LISTINI_DETTAGLIO ||--|{ LISTINI_DETTAGLIO_LOG : "versioni di prezzo"
    LISTINI_DETTAGLIO_LOG ||--o{ PRENOTAZIONI_DETTAGLIO : "prezzo applicato"
    IVE ||--o{ PRENOTAZIONI_DETTAGLIO : ""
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
                   int stato
                   datetime deleted_at }
    PRENOTAZIONI_DETTAGLIO { int id_dettaglio PK
                             int id_prenotazione FK
                             int id_corsa FK
                             int id_log FK
                             int id_targa FK
                             int quantita
                             decimal prezzo }
    MOVIMENTI_BIGLIETTI { int id_movimento PK
                          int id_prenotazione FK
                          string numero }
```
