# Documentazione dei tool MCP

Generata da `pw26.mcp_server.documenta` sugli schemi effettivi del server.

| Tool | Tipo | Descrizione |
|---|---|---|
| `cerca_corse` | lettura | Elenca le corse tra due porti in una data (AAAA-MM-GG), opzionalmente a partire da un orario (HH:MM). |
| `disponibilita_corsa` | lettura | Posti occupati e liberi per sezione della nave (passeggeri, garage auto, garage commerciali...). |
| `calcola_preventivo` | lettura | Calcola prezzi unitari, IVA e totale per i biglietti richiesti sul listino della corsa. Non scrive nulla. |
| `cerca_cliente` | lettura | Cerca clienti (agenzie, aziende o privati) per nome/ragione sociale, partita IVA, email o codice fiscale. |
| `dettaglio_prenotazione` | lettura | Restituisce una prenotazione dato il numero (es. P260000123): corse, righe, totale, pagato e stato. |
| `crea_prenotazione` | scrittura | SCRITTURA. Registra una nuova prenotazione dopo aver verificato listino e capacità della nave. |
| `annulla_prenotazione` | scrittura | SCRITTURA. Annulla una prenotazione non ancora emessa (storno contabile: il record resta, le righe sono stornate in negativo, nessun rimborso automatico). |

## `cerca_corse`

Elenca le corse tra due porti in una data (AAAA-MM-GG), opzionalmente a partire da un orario (HH:MM).

**Effetti sui dati:** Nessuno (sola lettura).

**Schema di ingresso**

```json
{
  "type": "object",
  "properties": {
    "partenza": {
      "title": "Partenza",
      "type": "string"
    },
    "arrivo": {
      "title": "Arrivo",
      "type": "string"
    },
    "data": {
      "title": "Data",
      "type": "string"
    },
    "dalle": {
      "anyOf": [
        {
          "type": "string"
        },
        {
          "type": "null"
        }
      ],
      "default": null,
      "title": "Dalle"
    }
  },
  "required": [
    "partenza",
    "arrivo",
    "data"
  ],
  "title": "cerca_corseArguments"
}
```

**Schema di uscita**

```json
{
  "$defs": {
    "Corsa": {
      "properties": {
        "id_corsa": {
          "title": "Id Corsa",
          "type": "integer"
        },
        "data": {
          "title": "Data",
          "type": "string"
        },
        "ora": {
          "title": "Ora",
          "type": "string"
        },
        "tratta": {
          "title": "Tratta",
          "type": "string"
        },
        "nave": {
          "title": "Nave",
          "type": "string"
        },
        "durata_minuti": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "title": "Durata Minuti"
        },
        "stato": {
          "description": "'regolare' oppure 'sospesa'/'chiusa'",
          "title": "Stato",
          "type": "string"
        }
…
```

**Esempio di invocazione**

```json
{"partenza": "Pozzuoli", "arrivo": "Ischia", "data": "2026-12-05", "dalle": "08:00"}
```

**Risposta (estratto)**

```json
{
  "result": [
    {
      "id_corsa": 136041,
      "data": "2026-12-05",
      "ora": "09:40",
      "tratta": "Pozzuoli - Ischia",
      "nave": "CAPO MISENO",
      "durata_minuti": 60,
      "stato": "regolare"
    },
    {
      "id_corsa": 136225,
      "data": "2026-12-05",
      "ora": "13:30",
      "tratta": "Pozzuoli - Ischia",
      "nave": "CAPO MISENO",
      "durata_minuti": 60,
      "stato": "regolare"
    },
    {
      "id_corsa": 136409,
      "data": "2026-12-05",
      "ora": "16:30",
      "tratta": "Pozzuoli - Ischia",
…
```

## `disponibilita_corsa`

Posti occupati e liberi per sezione della nave (passeggeri, garage auto, garage commerciali...).

**Effetti sui dati:** Nessuno (sola lettura).

**Schema di ingresso**

```json
{
  "type": "object",
  "properties": {
    "id_corsa": {
      "title": "Id Corsa",
      "type": "integer"
    }
  },
  "required": [
    "id_corsa"
  ],
  "title": "disponibilita_corsaArguments"
}
```

**Schema di uscita**

```json
{
  "$defs": {
    "Sezione": {
      "properties": {
        "sezione": {
          "title": "Sezione",
          "type": "string"
        },
        "capacita": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "description": "None = capacità non limitata in configurazione",
          "title": "Capacita"
        },
        "occupati": {
          "title": "Occupati",
          "type": "number"
        },
        "liberi": {
          "anyOf": [
            {
              "type": "number"
            },
            {
              "type": "null"
            }
          ],
          "description": "None = nessun limite",
          "title": "Liberi"
        }
      },
      "required": [
        "sezione",
        "capacita",
…
```

**Esempio di invocazione**

```json
{"id_corsa": 136041}
```

**Risposta (estratto)**

```json
{
  "result": [
    {
      "sezione": "GAR CAR",
      "capacita": null,
      "occupati": 0.0,
      "liberi": null
    },
    {
      "sezione": "GAR COM",
      "capacita": 150,
      "occupati": 0.0,
      "liberi": 150.0
    },
    {
      "sezione": "GAR COM > 8",
      "capacita": 100,
      "occupati": 0.0,
      "liberi": 100.0
    },
    {
      "sezione": "PAX",
      "capacita": 800,
      "occupati": 0.0,
      "liberi": 800.0
…
```

## `calcola_preventivo`

Calcola prezzi unitari, IVA e totale per i biglietti richiesti sul listino della corsa. Non scrive nulla.

**Effetti sui dati:** Nessuno (sola lettura).

**Schema di ingresso**

```json
{
  "type": "object",
  "$defs": {
    "RigaRichiesta": {
      "properties": {
        "codice_biglietto": {
          "description": "Codice del biglietto, es. DCKA (adulto), DCKB (bambino 4-12). Per i veicoli usare AUTO, CAMPER o COMMERCIALE insieme a lunghezza_m: il codice esatto lo sceglie il sistema",
          "title": "Codice Biglietto",
          "type": "string"
        },
        "quantita": {
          "maximum": 50,
          "minimum": 1,
          "title": "Quantita",
          "type": "integer"
        },
        "lunghezza_m": {
          "anyOf": [
            {
              "exclusiveMinimum": 0,
              "maximum": 20,
              "type": "number"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Lunghezza del veicolo in metri (con AUTO, CAMPER, COMMERCIALE)",
          "title": "Lunghezza M"
        }
      },
      "required": [
        "codice_biglietto",
        "quantita"
      ],
      "title": "RigaRichiesta",
      "type": "object"
    }
  },
  "properties": {
    "id_corsa": {
      "title": "Id Corsa",
      "type": "integer"
    },
    "righe": {
      "items": {
        "$ref": "#/$defs/RigaRichiesta"
      },
      "title": "Righe",
      "type": "array"
    },
    "tariffa": {
      "default": "ORD",
      "title": "Tariffa",
      "type": "string"
    }
  },
  "required": [
    "id_corsa",
    "righe"
  ],
  "title": "calcola_preventivoArguments"
}
```

**Schema di uscita**

```json
{
  "$defs": {
    "RigaPreventivo": {
      "properties": {
        "codice_biglietto": {
          "title": "Codice Biglietto",
          "type": "string"
        },
        "descrizione": {
          "title": "Descrizione",
          "type": "string"
        },
        "quantita": {
          "title": "Quantita",
          "type": "integer"
        },
        "prezzo_unitario": {
          "title": "Prezzo Unitario",
          "type": "number"
        },
        "iva_percentuale": {
          "title": "Iva Percentuale",
          "type": "integer"
        },
        "importo": {
          "title": "Importo",
          "type": "number"
        }
      },
      "required": [
        "codice_biglietto",
        "descrizione",
        "quantita",
        "prezzo_unitario",
        "iva_percentuale",
        "importo"
      ],
      "title": "RigaPreventivo",
      "type": "object"
    }
…
```

**Esempio di invocazione**

```json
{"id_corsa": 136041, "righe": [{"codice_biglietto": "DCKA", "quantita": 2}, {"codice_biglietto": "AA", "quantita": 1}], "tariffa": "ORD"}
```

**Risposta (estratto)**

```json
{
  "id_corsa": 136041,
  "tariffa": "ORD",
  "righe": [
    {
      "codice_biglietto": "DCKA",
      "descrizione": "PASSAGGIO PONTE ADULTO",
      "quantita": 2,
      "prezzo_unitario": 12.0,
      "iva_percentuale": 5,
      "importo": 24.0
    },
    {
      "codice_biglietto": "AA",
      "descrizione": "PASSAGGIO PONTE CON AUTO A SEGUITO FINO A 4 MT",
      "quantita": 1,
      "prezzo_unitario": 54.5,
      "iva_percentuale": 5,
      "importo": 54.5
    }
  ],
  "totale": 78.5
}
```

## `cerca_cliente`

Cerca clienti (agenzie, aziende o privati) per nome/ragione sociale, partita IVA, email o codice fiscale.

**Effetti sui dati:** Nessuno (sola lettura).

**Schema di ingresso**

```json
{
  "type": "object",
  "properties": {
    "testo": {
      "title": "Testo",
      "type": "string"
    }
  },
  "required": [
    "testo"
  ],
  "title": "cerca_clienteArguments"
}
```

**Schema di uscita**

```json
{
  "$defs": {
    "Cliente": {
      "properties": {
        "id_cliente": {
          "title": "Id Cliente",
          "type": "integer"
        },
        "nominativo": {
          "title": "Nominativo",
          "type": "string"
        },
        "partita_iva": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "title": "Partita Iva"
        },
        "citta": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ],
          "title": "Citta"
        },
        "email": {
          "anyOf": [
            {
              "type": "string"
            },
            {
…
```

**Esempio di invocazione**

```json
{"testo": "esempio.test"}
```

**Risposta (estratto)**

```json
{
  "result": [
    {
      "id_cliente": 717,
      "nominativo": "Adinolfi-Morandini SPA",
      "partita_iva": "22181690714",
      "citta": "Scandeluzza",
      "email": "adinolfimorandinispa716@esempio.test"
    },
    {
      "id_cliente": 777,
      "nominativo": "Agostinelli-Tomasetti Group",
      "partita_iva": "32698340398",
      "citta": "Romano Di Lombardia",
      "email": "agostinellitomasetti776@esempio.test"
    },
    {
      "id_cliente": 159,
      "nominativo": "Ajello, Taccola e Giolitti e figli",
      "partita_iva": "97767190776",
      "citta": "Castelvetere Sul Calore",
      "email": "ajellotaccolaegiolit158@esempio.test"
    },
    {
      "id_cliente": 316,
…
```

## `dettaglio_prenotazione`

Restituisce una prenotazione dato il numero (es. P260000123): corse, righe, totale, pagato e stato.

**Effetti sui dati:** Nessuno (sola lettura).

**Schema di ingresso**

```json
{
  "type": "object",
  "properties": {
    "numero": {
      "title": "Numero",
      "type": "string"
    }
  },
  "required": [
    "numero"
  ],
  "title": "dettaglio_prenotazioneArguments"
}
```

**Schema di uscita**

```json
{
  "$defs": {
    "Corsa": {
      "properties": {
        "id_corsa": {
          "title": "Id Corsa",
          "type": "integer"
        },
        "data": {
          "title": "Data",
          "type": "string"
        },
        "ora": {
          "title": "Ora",
          "type": "string"
        },
        "tratta": {
          "title": "Tratta",
          "type": "string"
        },
        "nave": {
          "title": "Nave",
          "type": "string"
        },
        "durata_minuti": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "title": "Durata Minuti"
        },
        "stato": {
          "description": "'regolare' oppure 'sospesa'/'chiusa'",
          "title": "Stato",
          "type": "string"
        }
…
```

**Esempio di invocazione**

```json
{"numero": "P260000001"}
```

**Risposta (estratto)**

```json
{
  "numero": "P260000001",
  "stato": "emessa",
  "creata_il": "2026-03-29 06:20:00",
  "cliente": "Renzi-Fagiani Group",
  "corse": [
    {
      "id_corsa": 129860,
      "data": "2026-04-16",
      "ora": "11:20",
      "tratta": "Procida - Pozzuoli",
      "nave": "GOLFO PRIMO",
      "durata_minuti": 40,
      "stato": "regolare"
    }
  ],
  "righe": [
    {
      "codice_biglietto": "AB",
      "descrizione": "PASSAGGIO PONTE CON AUTO A SEGUITO FINO A 4,5 MT",
      "quantita": 1,
      "prezzo_unitario": 65.5,
      "iva_percentuale": 5,
      "importo": 65.5
    }
…
```

## `crea_prenotazione`

SCRITTURA. Registra una nuova prenotazione dopo aver verificato listino e capacità della nave.

**Effetti sui dati:** Inserisce una riga in `prenotazioni` e una per biglietto in `prenotazioni_dettaglio`; riduce i posti liberi della corsa.

**Schema di ingresso**

```json
{
  "type": "object",
  "$defs": {
    "RigaRichiesta": {
      "properties": {
        "codice_biglietto": {
          "description": "Codice del biglietto, es. DCKA (adulto), DCKB (bambino 4-12). Per i veicoli usare AUTO, CAMPER o COMMERCIALE insieme a lunghezza_m: il codice esatto lo sceglie il sistema",
          "title": "Codice Biglietto",
          "type": "string"
        },
        "quantita": {
          "maximum": 50,
          "minimum": 1,
          "title": "Quantita",
          "type": "integer"
        },
        "lunghezza_m": {
          "anyOf": [
            {
              "exclusiveMinimum": 0,
              "maximum": 20,
              "type": "number"
            },
            {
              "type": "null"
            }
          ],
          "default": null,
          "description": "Lunghezza del veicolo in metri (con AUTO, CAMPER, COMMERCIALE)",
          "title": "Lunghezza M"
        }
      },
      "required": [
        "codice_biglietto",
        "quantita"
      ],
      "title": "RigaRichiesta",
      "type": "object"
    }
  },
  "properties": {
    "id_corsa": {
      "title": "Id Corsa",
      "type": "integer"
    },
    "id_cliente": {
      "title": "Id Cliente",
      "type": "integer"
    },
    "righe": {
      "items": {
        "$ref": "#/$defs/RigaRichiesta"
      },
      "title": "Righe",
      "type": "array"
    },
    "tariffa": {
      "default": "ORD",
      "title": "Tariffa",
      "type": "string"
    }
  },
  "required": [
    "id_corsa",
    "id_cliente",
    "righe"
  ],
  "title": "crea_prenotazioneArguments"
}
```

**Schema di uscita**

```json
{
  "$defs": {
    "Corsa": {
      "properties": {
        "id_corsa": {
          "title": "Id Corsa",
          "type": "integer"
        },
        "data": {
          "title": "Data",
          "type": "string"
        },
        "ora": {
          "title": "Ora",
          "type": "string"
        },
        "tratta": {
          "title": "Tratta",
          "type": "string"
        },
        "nave": {
          "title": "Nave",
          "type": "string"
        },
        "durata_minuti": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "title": "Durata Minuti"
        },
        "stato": {
          "description": "'regolare' oppure 'sospesa'/'chiusa'",
          "title": "Stato",
          "type": "string"
        }
…
```

**Esempio di invocazione**

```json
{"id_corsa": 136041, "id_cliente": 1, "righe": [{"codice_biglietto": "DCKA", "quantita": 2}], "tariffa": "ORD"}
```

_Tool di scrittura: nell'harness viene eseguito solo dopo conferma esplicita dell'utente (human-in-the-loop)._

## `annulla_prenotazione`

SCRITTURA. Annulla una prenotazione non ancora emessa (storno contabile: il record resta, le righe sono stornate in negativo, nessun rimborso automatico).

**Effetti sui dati:** Annullamento contabile (storno), in un'unica transazione: la prenotazione e le sue righe restano invariate; si inserisce una prenotazione di storno collegata (`id_prenotazione_master`) con le stesse righe a quantità negativa, causale di annullamento (`id_causale` = 2) e importi/IVA originari (stessi `id_log`, `prezzo`, `id_iva`); ogni riga originale riceve `id_dettaglio_slave`. Se era pagata, lo storno ha un pagamento negativo (stessa modalità) pari alla quota da restituire; `importo_rimborsato` resta 0 perché il rimborso è un'operazione separata. I posti tornano disponibili. Rifiutata se già annullata, se i biglietti sono emessi o se la prenotazione è in attesa di pagamento.

**Schema di ingresso**

```json
{
  "type": "object",
  "properties": {
    "numero": {
      "title": "Numero",
      "type": "string"
    }
  },
  "required": [
    "numero"
  ],
  "title": "annulla_prenotazioneArguments"
}
```

**Schema di uscita**

```json
{
  "$defs": {
    "Corsa": {
      "properties": {
        "id_corsa": {
          "title": "Id Corsa",
          "type": "integer"
        },
        "data": {
          "title": "Data",
          "type": "string"
        },
        "ora": {
          "title": "Ora",
          "type": "string"
        },
        "tratta": {
          "title": "Tratta",
          "type": "string"
        },
        "nave": {
          "title": "Nave",
          "type": "string"
        },
        "durata_minuti": {
          "anyOf": [
            {
              "type": "integer"
            },
            {
              "type": "null"
            }
          ],
          "title": "Durata Minuti"
        },
        "stato": {
          "description": "'regolare' oppure 'sospesa'/'chiusa'",
          "title": "Stato",
          "type": "string"
        }
…
```

**Esempio di invocazione**

```json
{"numero": "P260005997"}
```

_Tool di scrittura: nell'harness viene eseguito solo dopo conferma esplicita dell'utente (human-in-the-loop)._
