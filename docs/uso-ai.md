# Dichiarazione sull'uso di assistenti AI

La traccia del PW 26 richiede di indicare l'eventuale utilizzo di assistenti AI per la programmazione e per la scrittura
dell'elaborato.

**Strumento:** Claude Code (Anthropic), assistente di programmazione a riga di comando.

## Programmazione

| Attività | Ruolo dell'assistente | Ruolo dello studente |
|---|---|---|
| Scelta di processo, perimetro e architettura | Proposte e analisi critica delle alternative | Decisione, vincoli (struttura derivata da un gestionale reale, dati sintetici, modello locale, server dimostrativo) |
| Schema e dati sintetici | Traduzione dello schema in SQLite, generatore con Faker | Requisiti, verifica della plausibilità dei dati rispetto al dominio |
| Server MCP, harness, scenari | Prima stesura del codice e dei test | Revisione, esecuzione, verifica dei risultati, richiesta di correzioni |
| Diagnosi dei problemi | Analisi dei log e proposte di correzione | Validazione delle correzioni sui log e sui test |

Il ciclo agentico non usa framework che forniscano il ciclo già pronto: è scritto nel progetto (`src/pw26/harness/agente.py`).

## Scrittura dell'elaborato

L'assistente ha preparato una bozza strutturata secondo il template ufficiale (`docs/relazione/PW26_relazione.md`), basata
sul codice, sui log e sui risultati reali degli scenari. Lo studente ha fornito le informazioni sul contesto aziendale,
sui canali di vendita, sui volumi e sui tempi del back-office e sul percorso di studio, ha rivisto e rielaborato il
testo e ha verificato ogni dato numerico.

## Verifiche

Ogni affermazione quantitativa del rapporto (token, tempi, esiti) proviene dai file in `docs/risultati/` e
`logs/scenari/`, generati dall'esecuzione reale degli scenari, e non da stime dell'assistente.

## Revisione tecnica (dicembre 2026)

La revisione delle logiche di annullamento, disponibilità e conferma (`docs/revisione-tecnica.md`) è stata svolta con lo
stesso assistente. L'assistente ha confrontato il prototipo con la documentazione, il codice e query aggregate in sola
lettura sul gestionale di riferimento, ha proposto e implementato le correzioni con i relativi test e ha rieseguito gli
scenari. Le regole del gestionale reale sono riportate solo in forma concettuale; le scelte che si discostano sono
dichiarate come da confermare. Lo studente ha definito i requisiti della revisione e ne valida le scelte prima del
merge.
