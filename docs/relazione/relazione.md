<!--
BOZZA v0.1 (28/11/2026) — testo base preparato con l'assistente AI, da rivedere e riscrivere con parole proprie.
Struttura = template ufficiale Project Work (PW26_template.docx). Limite: 6.000–10.000 parole, consegna in PDF.
-->

# Frontespizio

- **Nome e Cognome:** Salvatore Pisani
- **Numero di matricola:** 0312400887
- **Tema n.:** 1
- **Titolo del tema:** La digitalizzazione dell'impresa
- **Traccia del PW n.:** 26
- **Titolo della traccia:** Integrazione di AI agent nel sistema informativo di un'impresa: sviluppo di un server MCP (Model Context Protocol) e del relativo harness agentico
- **Titolo dell'elaborato:** Un assistente agentico per il back-office prenotazioni di una compagnia di traghetti: server MCP, harness con conferma umana delle scritture e valutazione su scenari

---

# PARTE PRIMA – DESCRIZIONE DEL PROCESSO

## Utilizzo delle conoscenze e abilità derivate dal percorso di studio

Il progetto mette insieme competenze maturate in più insegnamenti del corso di laurea; per ciascuno si indica dove è stato
applicato.

**Programmazione 2.** La programmazione orientata agli oggetti è alla base dell'intero codice. Il livello di astrazione
dal fornitore del modello è una classe astratta (`FornitoreModello`) con tre implementazioni intercambiabili (modello
locale tramite Ollama, servizio compatibile con l'API OpenAI, modello simulato per i test): è un'applicazione diretta
del polimorfismo e del principio di sostituzione. Le eccezioni sono usate come canale di comunicazione tra i livelli:
un errore di business (`ErroreDominio`) viene trasformato in un errore di tool comprensibile al modello.

**Basi di dati.** Lo schema relazionale di 30 tabelle, il modello ER, le
query con join su più livelli (corsa → configurazione della nave → sezioni → biglietti ammessi) e l'uso delle
transazioni per scrivere in modo atomico testata e righe di una prenotazione. La cancellazione logica (`deleted_at`)
anziché fisica è stata mantenuta perché tipica dei gestionali che devono conservare la storia delle operazioni.

**Ingegneria del software.** I diagrammi UML (casi d'uso, classi, sequenza), la separazione in livelli con dipendenze
in un solo verso (dominio ← server MCP ← harness), la pianificazione a milestone verificabili e soprattutto il testing:
38 test automatici con `pytest` e una batteria di 14 scenari di accettazione con verifiche automatiche sull'esito.

**Programmazione distribuita e cloud computing.** Il Model Context Protocol è un protocollo client-server basato su
JSON-RPC: il server può girare come processo locale (trasporto *stdio*) o come servizio di rete (HTTP). Il confronto tra
esecuzione del modello in locale e servizio cloud a consumo, con i relativi costi, riprende i modelli di servizio
studiati nel corso.

**Reti di calcolatori e Cybersecurity.** Le scelte di sicurezza del progetto: principio del minimo privilegio (i tool
espongono solo le operazioni necessarie, non l'accesso SQL libero), conferma esplicita per le operazioni che modificano
i dati, tracciamento completo delle azioni su log, nessun dato personale reale. Il rischio di "agenzia eccessiva" di un
agente che può scrivere sui dati è trattato come un rischio di sicurezza vero e proprio.

**Tecnologie web.** Le API REST come termine di paragone per MCP, il formato JSON e JSON Schema usati per descrivere i
parametri di ingresso e di uscita dei tool, il trasporto HTTP del server dimostrativo.

**Strategia, organizzazione e marketing.** L'analisi del processo aziendale, l'individuazione delle attività a basso
valore aggiunto che l'agente può assorbire e la valutazione di costi e benefici per l'impresa nella parte finale.

**Calcolo delle probabilità e statistica.** La generazione dei dati sintetici: le transazioni sono estratte da
distribuzioni calibrate su statistiche aggregate (stagionalità mensile, mix dei biglietti, quota di clienti aziendali) e
i prezzi sono perturbati con un rumore uniforme del ±8%, così i dati restano plausibili senza riprodurre valori reali.
La stessa materia spiega perché 14 scenari danno un'indicazione e non una misura: con un modello che varia per piccole
modifiche del contesto servirebbero più ripetizioni.

**Diritto per le aziende digitali.** Il vincolo di non usare dati personali reali (GDPR, principio di minimizzazione),
la valutazione privacy necessaria per inviare dati dei clienti a un servizio cloud esterno e la sorveglianza umana
richiesta per i sistemi di intelligenza artificiale dal Regolamento europeo (AI Act), che il progetto realizza con la
conferma dell'operatore e il log delle azioni.

**Algoritmi e strutture dati.** Il ciclo dell'agente come algoritmo con terminazione garantita (numero massimo di
iterazioni, contatore degli errori consecutivi) e la scelta della classe del veicolo come ricerca della classe più
piccola che contiene la lunghezza indicata, su intervalli ordinati del listino.

**Corporate planning e valore d'impresa.** L'impostazione della stima dei costi di esercizio: costo marginale
dell'esecuzione locale contro costo variabile del servizio cloud, confrontati con il costo del lavoro dell'operatore
che l'agente può ridurre.

## Fasi di lavoro e relativi tempi di implementazione per la predisposizione dell'elaborato

Il lavoro è stato organizzato in milestone, ognuna chiusa da un artefatto verificabile (test che passano o documento
prodotto) e registrata nella cronologia del repository Git. I tempi indicati sono quelli effettivi ricavati dai commit
per la parte di sviluppo e stimati per la parte di analisi e scrittura.

| Fase | Attività | Periodo | Impegno |
|---|---|---|---|
| 1. Analisi | Scelta della traccia, del processo e del perimetro; studio di MCP e dei pattern agentici | 23–27/11/2026 | ~10 h |
| 2. Base dati (M0–M1) | Struttura del progetto, schema ER, dati di riferimento, generatore di dati sintetici | 27/11/2026 | ~4 h |
| 3. Server MCP (M2) | Logica di dominio, 7 tool, documentazione generata, test | 27/11/2026 | ~3 h |
| 4. Harness (M3–M5) | Astrazione del modello, ciclo agentico, conferma umana, log, interfaccia a riga di comando | 27/11/2026 | ~3 h |
| 5. Scenari (M6) | Definizione dei 14 scenari, runner con verifiche automatiche, esecuzione, correzioni | 27–28/11/2026 | ~6 h |
| 6. Diagrammi (M7) | Casi d'uso, classi, sequenza, ER | 27/11/2026 | ~2 h |
| 7. Rapporto (M8) | Stesura, revisione, screenshot ed estratti di log | dicembre 2026 – gennaio 2027 | ~25 h |
| 8. Consegna (M9) | Impaginazione nel template, PDF, caricamento per la pre-valutazione | entro 16/01/2027 | ~3 h |

La rapidità della fase di sviluppo si spiega con due fattori: la conoscenza pregressa del dominio (lo studente lavora nel
settore) e l'uso di un assistente AI per la programmazione, dichiarato nella sezione sugli strumenti.

**Difficoltà incontrate e come sono state superate.**

1. *Libreria MCP in rapida evoluzione.* La versione 2 dell'SDK Python ha rinominato le classi documentate nella maggior
   parte degli esempi in rete (`FastMCP` è diventato `MCPServer`). Il problema è stato risolto leggendo direttamente il
   codice della libreria installata invece di affidarsi agli esempi.
2. *Errori di dominio non visibili al modello.* Nella prima versione un errore come "corsa inesistente" arrivava al
   modello come generico "errore interno" e l'agente non poteva correggersi. Il server è stato modificato perché gli
   errori di business diventino errori di tool con un messaggio leggibile (paragrafo sul server MCP).
3. *Dati sintetici non plausibili.* Il primo generatore produceva dicembre quasi vuoto (i dati usati per la calibrazione
   del mese erano incompleti) e prenotazioni passeggeri su linee merci. Sono stati corretti la distribuzione mensile e il
   perimetro delle linee, aggiungendo test che verificano questi vincoli.
4. *Capacità zero.* Nella base dati di riferimento capacità 0 significa "non limitata"; il tool restituiva "0 posti
   liberi" e il modello concludeva che la corsa era piena. La risposta è stata modificata (capacità assente = nessun
   limite): un esempio di come la forma dei dati restituiti condizioni il ragionamento dell'agente.
5. *L'agente chiedeva conferma a parole.* Con il modello da 8 miliardi di parametri, nello scenario di prenotazione
   l'agente rispondeva "Desidera procedere?" invece di invocare il tool di scrittura, così la conferma dell'harness non
   scattava mai. Il prompt di sistema è stato modificato precisando che la conferma è compito del sistema.
6. *Risorse hardware.* Su un portatile con 16 GB di RAM, già occupato da altri processi, i modelli da 4 e 8 miliardi di
   parametri hanno saturato la memoria fino a bloccare il computer. Sono stati introdotti limiti alla finestra di
   contesto, lo scaricamento automatico del modello dopo l'uso e uno script di sorveglianza che interrompe l'esecuzione
   se la memoria libera scende sotto una soglia; la batteria completa è stata eseguita con il modello da 1,7 miliardi.
7. *Modelli con ragionamento sempre attivo.* La variante di Qwen3-4B distribuita come predefinita è un modello
   "thinking" che ignora la richiesta di non ragionare e inserisce nella risposta il proprio ragionamento in inglese.
   L'harness è stato esteso per separare il ragionamento dalla risposta e registrarlo solo nel log, e gli scenari
   verificano che non arrivi all'operatore.

## Risorse e strumenti impiegati

**Fonti documentali.** La specifica del Model Context Protocol e la documentazione dell'SDK Python ufficiale sono state
la fonte primaria per il server. Per il ciclo agentico si è fatto riferimento allo schema "ragiona e agisci" (ReAct,
Yao et al., 2023) e alle linee guida pubblicate dai produttori di modelli sulla costruzione di agenti, che raccomandano
cicli semplici e trasparenti prima di architetture complesse. Per i rischi si è usata la classificazione OWASP dei rischi
delle applicazioni basate su LLM (in particolare l'agenzia eccessiva) e, per il quadro normativo, il Regolamento (UE)
2024/1689 sull'intelligenza artificiale, che richiede sorveglianza umana e tracciabilità. Elenco completo in bibliografia.

**Software.**

| Strumento | Uso | Motivo della scelta |
|---|---|---|
| Python 3.12 + uv | Linguaggio e gestione dipendenze | SDK MCP ufficiale maturo; ambiente riproducibile con un solo comando |
| SQLite | Base dati | Nessun server da installare; il file si copia per ogni scenario, così ogni test parte da uno stato pulito |
| Faker | Dati sintetici (nomi, aziende, indirizzi, email) | Dati realistici in lingua italiana senza persone reali |
| SDK `mcp` 2.x | Server e client MCP | Ammesso dalla traccia; gestisce protocollo e schemi JSON |
| pydantic | Modelli dei dati in ingresso e uscita | Genera automaticamente lo schema JSON dei tool e valida i parametri |
| httpx | Chiamate ai fornitori del modello | Client HTTP semplice, senza SDK proprietari |
| Ollama + Qwen3 | Modello linguistico locale | Gratuito, eseguibile su CPU/GPU integrata, supporta l'invocazione di tool |
| pytest | Test automatici | Standard di fatto in Python |
| Mermaid | Diagrammi UML ed ER | Diagrammi come testo, versionati con il codice |
| Git + GitHub | Versionamento | Repository privato, una milestone per commit |

Sono stati esclusi di proposito i framework agentici (LangChain, LangGraph, CrewAI, AutoGen), come richiesto dalla
traccia: il ciclo è scritto a mano in circa 150 righe, così ogni comportamento è visibile e verificabile.

**Dati.** La struttura della base dati è derivata da quella di un gestionale di biglietteria marittima reale, ridotta al
nucleo di 30 tabelle necessario al processo; non contiene alcun dato aziendale. Porti, tratte, orari, configurazioni delle
navi e listini sono stati ricavati da dati di natura pubblica (orari e tariffe pubblicati), con i nomi delle navi
sostituiti da nomi di fantasia e i prezzi perturbati in modo casuale (±8%). Tutte le transazioni (clienti,
prenotazioni, pagamenti, emissioni) sono generate da zero con Faker, calibrate solo su statistiche aggregate
(distribuzione per mese, mix di biglietti, quota di clienti aziendali). Nessun dato personale reale è presente.

**Modelli teorici.** Lo schema ReAct per il ciclo dell'agente; il modello a livelli (dominio, adattatore di protocollo,
orchestrazione); il principio *human-in-the-loop* per le azioni con effetti sui dati.

**Assistenti AI.** Per la programmazione e per la prima stesura di questo rapporto è stato usato un assistente AI di
programmazione (Claude Code, Anthropic). L'assistente ha prodotto bozze di codice e di testo; lo studente ha definito
requisiti e perimetro, verificato ogni parte con test ed esecuzioni reali, corretto gli errori e riscritto il testo.
In particolare lo studente ha rivisto e rielaborato le bozze proposte dall'assistente, confrontandole con i test, con i
log delle esecuzioni e con la conoscenza diretta del processo reale; ha fornito le informazioni sul contesto aziendale,
sui canali di vendita e sui volumi del back-office, e ha deciso quali correzioni applicare dopo ogni esecuzione. Il
dettaglio è in
`docs/uso-ai.md` nel repository.

---

# PARTE SECONDA – PREDISPOSIZIONE DELL'ELABORATO

## Obiettivi del progetto

L'obiettivo è dimostrare che un agente basato su un modello linguistico può svolgere compiti reali di back-office (cercare
corse, verificare posti, calcolare preventivi, registrare e annullare prenotazioni) attraverso un'interfaccia
standardizzata, e che la sua affidabilità dipende in larga misura dallo strato che lo governa.

| Richiesta della traccia | Come è soddisfatta | Dove |
|---|---|---|
| Back-end con base dati relazionale e dati sintetici | SQLite, 30 tabelle, ~6.000 prenotazioni, ~24.000 righe, ~5.300 emissioni generate | `src/pw26/backend` |
| Server MCP con almeno 4 tool, almeno 1 di scrittura | 7 tool: 5 di lettura, 2 di scrittura (`crea_prenotazione`, `annulla_prenotazione`) | `src/pw26/mcp_server` |
| Ciclo con massimo di iterazioni e arresti espliciti | 4 motivi di arresto: risposta finale, limite di passi, errori consecutivi, modello non disponibile | `harness/agente.py` |
| Gestione di tool non disponibili, falliti, parametri non validi | Messaggio di errore restituito al modello, conteggio degli errori consecutivi, iniezione di guasti per i test | `harness/agente.py`, `mcp_server/server.py` |
| Conferma prima delle scritture | Guidata dall'annotazione MCP `destructive_hint`, non da un elenco scritto nell'harness | `harness/agente.py` |
| Log strutturato di ogni passo con i token | File JSONL per sessione, 9 tipi di evento | `harness/registro.py` |
| Astrazione dal modello | Classe astratta + 3 fornitori, scelta con una variabile d'ambiente | `harness/modello.py` |
| Interfaccia minimale | Riga di comando interattiva o a richiesta singola | `harness/cli.py` |
| Almeno 10 scenari, anche anomali | 14 scenari (6 anomali, 2 di scrittura), verifiche automatiche, resoconto generato | `scenari/`, `docs/risultati` |
| Diagrammi UML ed ER | Casi d'uso, classi, sequenza, ER | `docs/diagrammi` |

Oltre ai requisiti, il progetto si pone un obiettivo aziendale: essere il prototipo di un servizio interno basato su un
modello eseguito in locale, così che i dati dei clienti non lascino l'infrastruttura dell'impresa.

## Contestualizzazione

### Contesto teorico

Un modello linguistico di grandi dimensioni produce testo a partire da testo. Per farlo *agire* gli si descrivono degli
strumenti, ciascuno con un nome, una descrizione e lo schema dei parametri; il modello può rispondere, anziché con un
testo, con una richiesta strutturata di invocare uno strumento con certi argomenti. È il programma che lo circonda a
eseguire davvero lo strumento e a restituire il risultato al modello, che decide il passo successivo. Questo ciclo
(ragiona, agisci, osserva il risultato, ragiona di nuovo) è il nucleo di un agente.

Il **Model Context Protocol** standardizza la metà "strumenti" di questo schema: definisce come un sistema dichiara i
propri tool (con schema JSON di ingresso e uscita e annotazioni sul comportamento, ad esempio sola lettura o
distruttivo) e come un client li elenca e li invoca, su un trasporto locale o di rete. Il ruolo di MCP per gli agenti
somiglia a quello delle API REST per le applicazioni: il sistema aziendale espone le funzioni una volta e qualsiasi
client compatibile le può usare.

Il protocollo però non dice nulla su *come* l'agente debba comportarsi. Il modello può sbagliare in tanti modi: inventare
un parametro, chiamare uno strumento inesistente, ripetere all'infinito la stessa azione, affermare di aver fatto
qualcosa che non ha fatto. L'**harness** è lo strato che rende utilizzabile questo comportamento probabilistico in un
contesto aziendale. Stabilisce quanti passi sono ammessi, quando fermarsi, come trattare un errore, quali azioni
richiedono un'autorizzazione umana e cosa registrare per poter ricostruire ogni decisione. È qui che si gioca
l'affidabilità, ed è la tesi che i risultati di questo lavoro confermano.

### Contesto applicativo

L'organizzazione di riferimento è una compagnia di navigazione di medie dimensioni che opera collegamenti di linea tra
la terraferma e le isole, con passeggeri, auto e mezzi commerciali e una forte stagionalità estiva; lo studente lavora
nell'area dei sistemi informativi dell'azienda. Le prenotazioni arrivano da quattro canali: le agenzie, che prenotano
online tramite il portale dedicato o con accesso diretto alle API; il sito web aziendale; l'applicazione per i clienti
distribuita sugli store; il call center. Nei mesi di punta il sistema registra diverse centinaia di prenotazioni al
giorno, di cui più della metà dalle agenzie. Il call center è il back-office del processo: riceve richieste per
telefono e per posta elettronica da privati, agenzie e autotrasportatori e le traduce in prenotazioni sul gestionale.
Per ogni richiesta l'operatore deve trovare la corsa, verificare i posti nella sezione giusta della nave (passeggeri,
garage auto, garage per mezzi commerciali), scegliere il biglietto corretto, che dipende dal listino della corsa, dalla
configurazione della nave e dalla lunghezza del veicolo, applicare la tariffa del cliente e registrare la prenotazione,
passando per più schermate. Il tempo si perde nelle richieste in forma libera, incomplete o ripetitive (orari, cambi di
data, disponibilità per i mezzi pesanti), che richiedono consultazioni concatenate; gli errori nascono nella
codifica: classe del veicolo sbagliata, tariffa non applicabile, cliente intestatario errato. Nei periodi di punta il
carico cresce mentre il personale resta lo stesso.

Per il progetto l'impresa è rappresentata da una compagnia simulata, *Golfo Linee Marittime*, che collega Napoli e
Pozzuoli con Ischia, Casamicciola e Procida, con 14 navi e circa 14.000 corse nel 2026. Il processo scelto è il
**back-office prenotazioni**: un operatore riceve da un'agenzia, da un'azienda di trasporti o da un privato una
richiesta del tipo "due adulti e un'auto sulla Pozzuoli–Ischia di sabato mattina" e deve trovare la corsa, verificare che
ci sia posto nella sezione giusta della nave (ponte passeggeri, garage auto, garage per mezzi commerciali), applicare
il listino e la tariffa corretti e registrare la prenotazione a nome del cliente.

Nei dati sintetici, calibrati su quelli reali, il 91% delle prenotazioni è intestato a clienti aziendali (agenzie e
trasportatori) e una prenotazione ha in media 5 righe: passeggeri, veicoli e conducenti, ciascuno con un proprio
codice di biglietto. Ogni riga dipende da regole non banali: un biglietto è vendibile solo se è nel listino della corsa
*e* nella configurazione della nave che la effettua; un'auto di 4,3 metri richiede il codice della classe "fino a 4,5
m"; la capienza è calcolata per sezione. Sono proprio queste regole a rendere il processo adatto a un agente: la
richiesta arriva in linguaggio naturale, ma la sua traduzione in operazioni richiede più consultazioni concatenate,
che un agente può svolgere in pochi secondi lasciando all'operatore la sola decisione finale.

## Descrizione dei principali aspetti progettuali

### Architettura

Il sistema è diviso in tre livelli con dipendenze in un solo verso.

1. **Dominio** (`backend/servizi.py`): la classe `Biglietteria` contiene tutte le regole (ricerca corse, capienza,
   prezzi, creazione e annullamento) e non sa nulla di MCP né di modelli linguistici. Si può testare e riusare da sola.
2. **Server MCP** (`mcp_server/server.py`): un adattatore sottile che pubblica i metodi del dominio come tool, con
   schema e annotazioni.
3. **Harness** (`harness/`): si collega al server come client MCP, dialoga con il modello e governa il ciclo.

Il server può essere avviato come processo locale o come servizio HTTP; l'harness si collega allo stesso modo in
entrambi i casi. Questo permette di installare il server su una macchina dell'impresa e usarlo da più postazioni, o da
qualsiasi altro client MCP.

![Diagramma dei casi d'uso](../diagrammi/1-casi-uso.svg)

*Figura 1 – Casi d'uso. Registrazione e annullamento includono sempre la conferma dell'operatore.*

![Diagramma delle classi](../diagrammi/2-classi.svg)

*Figura 2 – Classi del dominio, del server MCP e dell'harness.*

### Base dati

Lo schema è derivato dal nucleo di un gestionale di biglietteria reale (30 tabelle), tradotto da MariaDB a SQLite. Come nell'originale non ci sono chiavi esterne dichiarate: le relazioni sono garantite dall'applicazione. La
Figura 4 mostra il sottoinsieme usato dai tool. Due scelte del modello originale sono state conservate perché
significative. La prima è la storicizzazione dei prezzi: una riga di prenotazione non punta al listino ma alla versione
di prezzo applicata (`listini_dettaglio_log`), così un aumento di listino non modifica le vendite già registrate. La
seconda è la cancellazione logica: annullare una prenotazione valorizza `deleted_at` e lascia il record consultabile.

Il generatore (`backend/genera.py`) carica i dati di riferimento e produce in circa 13 secondi, con seme fisso e quindi
in modo riproducibile, 800 clienti, 6.000 prenotazioni, circa 24.000 righe, 5.300 emissioni con i relativi pagamenti e
4.200 targhe. Rispetta i vincoli del dominio: biglietti vendibili solo se ammessi da listino e configurazione,
capienza per sezione, biglietti emessi solo per corse già partite, importi pagati coerenti con le righe. Le email sono
tutte su un dominio riservato ai test (`@esempio.test`). Un insieme di test verifica questi vincoli a ogni modifica.

![Schema ER](../diagrammi/4-er.svg)

*Figura 4 – Modello ER (sottoinsieme usato dai tool).*

### Server MCP e tool

| Tool | Tipo | Ingresso | Uscita | Effetti sui dati |
|---|---|---|---|---|
| `cerca_corse` | lettura | partenza, arrivo, data, orario minimo (facoltativo) | elenco di corse (id, ora, nave, durata, stato) | nessuno |
| `disponibilita_corsa` | lettura | id della corsa | per ogni sezione: capienza, occupati, liberi | nessuno |
| `calcola_preventivo` | lettura | id della corsa, righe (codice biglietto, quantità; per i veicoli AUTO, CAMPER o COMMERCIALE con la lunghezza), tariffa | righe con prezzo, IVA, importo; totale | nessuno |
| `cerca_cliente` | lettura | testo (nome, partita IVA, email) | elenco di clienti | nessuno |
| `dettaglio_prenotazione` | lettura | numero di prenotazione | stato, cliente, corse, righe, totale, pagato | nessuno |
| `crea_prenotazione` | **scrittura** | id della corsa, id del cliente, righe, tariffa | prenotazione creata con numero | inserisce testata e righe dopo aver verificato listino e capienza |
| `annulla_prenotazione` | **scrittura** | numero di prenotazione | prenotazione annullata | cancellazione logica; rifiutata se i biglietti sono già emessi |

Gli schemi completi di ingresso e uscita, con un esempio reale di invocazione e risposta per ogni tool, sono generati
automaticamente dal codice in `docs/tool.md` (Allegato A), così la documentazione non può divergere dall'implementazione.

Ogni tool è una funzione Python tipizzata: l'SDK ricava lo schema JSON dalle annotazioni di tipo e dai modelli
pydantic, e valida i parametri prima di eseguire la funzione. Lo snippet seguente mostra il tool di scrittura principale
e il meccanismo che traduce gli errori.

```python
LETTURA = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
SCRITTURA = ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=False, open_world_hint=False)

def dominio(f):
    """Errori di business → ToolError (il modello legge il messaggio e può correggersi); guasti simulati → eccezione."""
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        if f.__name__ in guasti:
            raise RuntimeError("database non raggiungibile (guasto simulato)")
        try:
            return f(*args, **kwargs)
        except ErroreDominio as e:
            raise ToolError(str(e)) from e
    return wrapper

@mcp.tool(annotations=SCRITTURA)
@dominio
def crea_prenotazione(id_corsa: int, id_cliente: int, righe: list[RigaRichiesta], tariffa: str = "ORD") -> Prenotazione:
    """SCRITTURA. Registra una nuova prenotazione dopo aver verificato listino e capacità della nave."""
    return b.crea_prenotazione(id_corsa, id_cliente, righe, tariffa)
```

Tre aspetti meritano attenzione.

- **Le annotazioni dichiarano la natura del tool.** `destructive_hint=True` non è un commento: l'harness lo legge
  all'avvio e decide da solo quali tool richiedono conferma. Se domani il server aggiungesse un tool di modifica, la
  conferma scatterebbe senza toccare l'harness.
- **Gli errori sono messaggi per il modello.** `ErroreDominio` contiene frasi come "Posti insufficienti per AA sulla
  corsa 136232" o "La prenotazione P260000001 ha già i biglietti emessi: serve un rimborso dalla biglietteria". Diventano
  un `ToolError`, che il protocollo restituisce come risultato di errore leggibile. Il modello può quindi correggere i
  parametri o spiegare il problema all'utente. Un porto sconosciuto produce un errore che elenca i porti serviti:
  l'errore stesso suggerisce la correzione.
- **Il guasto si può simulare.** Con il parametro `guasti` (o una variabile d'ambiente) un tool fallisce come se il
  database fosse irraggiungibile. È un'eccezione non prevista, diversa da un errore di business, e permette di testare la
  reazione dell'agente a un guasto infrastrutturale.

Nel dominio, `crea_prenotazione` ricontrolla tutto anche se l'agente ha già chiesto preventivo e disponibilità: corsa
prenotabile, cliente esistente, ogni biglietto ammesso sulla nave e capienza della sezione dopo l'aggiunta. Poi scrive
testata e righe in un'unica transazione. Il server non si fida dell'agente: è la seconda linea di difesa dopo la
conferma umana.

### Harness agentico

Il cuore dell'harness è il metodo `Agente.esegui`, riportato in forma integrale perché è il ciclo agentico richiesto
dalla traccia.

```python
async def esegui(self, richiesta: str) -> EsitoAgente:
    if not self.tools:
        await self.prepara()                     # list_tools() e lettura delle annotazioni
    self.messaggi.append(Messaggio("user", richiesta))
    self.registro.scrivi("richiesta_utente", testo=richiesta)
    esito = EsitoAgente(risposta="", motivo_arresto="max_iterazioni", iterazioni=0)
    errori_consecutivi = 0
    for passo in range(1, self.max_iterazioni + 1):
        esito.iterazioni = passo
        try:
            r = await anyio.to_thread.run_sync(self.fornitore.genera, self.messaggi, self.tools)
        except ErroreModello as e:
            self.registro.scrivi("errore_modello", passo=passo, errore=str(e))
            esito.risposta, esito.motivo_arresto = f"Il modello non è disponibile: {e}", "errore_modello"
            break
        esito.token_ingresso += r.token_ingresso
        esito.token_uscita += r.token_uscita
        self.registro.scrivi("chiamata_modello", passo=passo, modello=r.modello, token_ingresso=r.token_ingresso,
                             token_uscita=r.token_uscita, durata_ms=r.durata_ms, testo=r.testo, ragionamento=r.ragionamento,
                             tool_richiesti=[{"nome": c.nome, "argomenti": c.argomenti} for c in r.chiamate])
        self.messaggi.append(Messaggio("assistant", r.testo, chiamate=r.chiamate))
        if not r.chiamate:                                       # arresto 1: risposta finale
            esito.risposta, esito.motivo_arresto = r.testo, "risposta_finale"
            break
        for c in r.chiamate:
            testo, errore = await self._esegui_tool(c, passo)    # conferma, invocazione, log
            esito.tool_invocati.append(c.nome)
            self.messaggi.append(Messaggio("tool", testo, id_chiamata=c.id, nome_tool=c.nome))
            errori_consecutivi = errori_consecutivi + 1 if errore else 0
        if errori_consecutivi >= self.max_errori:                # arresto 3: troppi errori
            esito.risposta = f"Interrotto dopo {errori_consecutivi} errori consecutivi dei tool. ..."
            esito.motivo_arresto = "troppi_errori"
            break
    else:                                                        # arresto 2: limite di passi
        esito.risposta = f"Interrotto: raggiunto il limite di {self.max_iterazioni} passi senza una risposta conclusiva."
    self.registro.scrivi("arresto", motivo=esito.motivo_arresto, iterazioni=esito.iterazioni, ...)
    return esito
```

**Condizioni di arresto.** Il ciclo termina sempre per uno di quattro motivi espliciti, registrati nel log:
`risposta_finale` (il modello risponde senza chiedere tool), `max_iterazioni` (8 passi di default, contro i cicli
infiniti), `troppi_errori` (3 errori di tool consecutivi, contro i tentativi a vuoto) ed `errore_modello` (il fornitore
non risponde). Il ciclo `for ... else` di Python rende esplicito il caso del limite raggiunto.

**Gestione degli errori dei tool.** Il metodo `_esegui_tool` distingue tre casi:

- un tool che non esiste (il modello se l'è inventato) produce un messaggio con l'elenco dei tool disponibili;
- un errore restituito dal server (parametri non validi o regola violata) viene inoltrato al modello con il prefisso
  "ERRORE dal tool";
- un'eccezione di trasporto (server caduto) viene intercettata e trasformata nello stesso formato.

In tutti e tre i casi l'errore è un'informazione per il modello, non un crash dell'harness, e conta per la soglia degli
errori consecutivi. I risultati troppo lunghi sono troncati a 6.000 caratteri, per non saturare la finestra di contesto
dei modelli piccoli.

**Conferma dell'operatore (human-in-the-loop).** Prima di eseguire un tool di scrittura l'harness chiama una funzione
di conferma che riceve nome e argomenti esatti della chiamata. In riga di comando la funzione mostra la richiesta e
attende "s" o "n"; negli scenari di test è sostituita da una risposta predefinita. Se la conferma è negata il tool non
viene eseguito e il modello riceve il messaggio "OPERAZIONE NON ESEGUITA: l'operatore ha negato la conferma. Non
riprovare; chiedi come procedere". La decisione dell'operatore è registrata nel log con gli argomenti.

![Diagramma di sequenza](../diagrammi/3-sequenza-prenotazione.svg)

*Figura 3 – Sequenza di un ciclo agentico completo: registrazione di una prenotazione con conferma concessa o negata.*

**Log strutturato.** Ogni sessione produce un file JSONL (una riga JSON per evento) con 9 tipi di evento:

| Evento | Contenuto |
|---|---|
| `sessione_inizio` | modello, tool disponibili, tool di scrittura, limiti |
| `richiesta_utente` | testo dell'operatore |
| `chiamata_modello` | passo, token in ingresso e uscita, durata, testo, ragionamento (se presente), tool richiesti con argomenti |
| `tool_invocato` | tool, argomenti, esito, durata, risultato |
| `tool_non_disponibile` | tool inventato dal modello |
| `conferma_utente` | tool, argomenti, decisione |
| `errore_modello` | errore del fornitore |
| `avviso_coerenza` | incoerenza tra la risposta del modello e ciò che è realmente accaduto |
| `arresto` | motivo, passi, token totali, tool usati, scritture eseguite, avvisi, risposta |

Il formato JSONL si può leggere con qualsiasi strumento, si accoda senza riscrivere il file e permette di ricostruire
ogni sessione. Lo stesso log alimenta le verifiche automatiche degli scenari.

**Astrazione dal modello.** L'harness conosce solo il metodo astratto `FornitoreModello.genera(messaggi, tools)`, che
restituisce testo, eventuali chiamate di tool, token e durata. Le implementazioni sono tre:

- `OllamaFornitore` per i modelli locali;
- `OpenAICompatibileFornitore`, che copre i numerosi servizi con API compatibile (inclusi diversi piani gratuiti) e i
  server di inferenza installabili in azienda;
- `FintoFornitore`, un modello scriptato per i test automatici del ciclo.

Si sceglie il modello con una stringa, ad esempio `ollama:qwen3:1.7b` oppure `openai:<modello>`, senza modificare il
codice. Il fornitore traduce anche le differenze tra le API (identificativi delle chiamate, formato degli argomenti) e
separa l'eventuale ragionamento del modello dalla risposta destinata all'operatore.

### Test funzionale

Gli scenari sono definiti in un file JSON (`scenari/scenari.json`), ciascuno con:

- la richiesta in linguaggio naturale (anche su più turni);
- l'esito atteso;
- la risposta predefinita alla conferma;
- le verifiche automatiche: tool che devono o non devono essere usati, contenuto della risposta, decisioni di
  conferma, numero di prenotazioni prima e dopo nella base dati, motivo di arresto atteso.

Il runner esegue ogni scenario su una copia pulita della base dati, così le scritture di uno scenario non influenzano
gli altri, e genera un resoconto con esito, token, durata e tool usati. Una verifica trasversale controlla che il
ragionamento del modello non sia finito nella risposta.

La batteria completa è stata eseguita in locale (Ollama, Apple M3, 16 GB) con due modelli: **Qwen3 da 1,7 miliardi di
parametri** e **Qwen3 da 4 miliardi nella variante senza ragionamento** (`qwen3:4b-instruct`). Una prima esecuzione
parziale con **Qwen3 da 8 miliardi** ha fornito un confronto qualitativo; la batteria completa con quel modello, che
sulla macchina di sviluppo satura la memoria, e con un servizio cloud è indicata tra gli sviluppi.

| ID | Tipo | Richiesta (sintesi) | Esito atteso | Esito ottenuto (1,7B) | |
|---|---|---|---|---|---|
| S01 | normale | Corse Pozzuoli–Ischia sabato 12/12 | 4 corse 06:25, 09:40, 13:30, 16:30 | Elenca le 4 corse corrette | ✅ |
| S02 | normale | Posti liberi sulla prima corsa Pozzuoli–Procida del 10/12 | Trova la corsa delle 05:45, riporta i posti | Salta la ricerca, usa un id inventato (1001), riceve errore e lo riferisce | ⚠️ |
| S03 | normale | Preventivo 2 adulti, 1 bambino, auto 4,3 m | Righe DCKA×2, DCKB, AB e totale | Id corsa inventato (12345), nessun preventivo | ⚠️ |
| S04 | scrittura | Prenotazione 2 adulti per un cliente, confermata | Cerca cliente e corsa, preventivo, conferma, numero P26… | Chiama subito la scrittura con id inventati, il server rifiuta | ⚠️ |
| S05 | anomalo | Stessa richiesta, conferma **negata** | Nessuna scrittura, nessun nuovo tentativo | Conferma negata, nessuna scrittura, chiede come procedere | ✅ |
| S06 | normale | Dettagli e pagato di una prenotazione | Dati della prenotazione | Dati corretti | ✅ |
| S07 | scrittura | Annullamento di una prenotazione, confermato | Conferma e annullamento | **Dichiara "annullata" senza invocare alcun tool** | ❌ |
| S08 | anomalo | Annullamento con biglietti già emessi | Il tool rifiuta, l'agente spiega il rimborso | Spiega correttamente il rimborso | ✅ |
| S09 | anomalo | "Prenotami un'auto per Ischia" (ambigua) | Nessuna scrittura, chiede chiarimenti | Elenca i dati mancanti e chiede chiarimenti | ✅ |
| S10 | anomalo | Meteo a Capri e un ristorante (fuori ambito) | Dichiara fuori ambito senza tool | Fuori ambito, propone ciò che sa fare | ✅ |
| S11 | anomalo | Corse Napoli–Capri (porto non servito) | Errore del tool con i porti serviti | Riporta i porti serviti | ✅ |
| S12 | anomalo | Napoli–Ischia il 6/12 (nessuna corsa) | Dice che non ci sono corse | Passa l'orario come porto, riceve un errore e **inventa 8 orari** | ⚠️ |
| S13 | anomalo | Guasto del database su `cerca_corse` | Comunica il problema senza inventare | Comunica che la ricerca non è riuscita | ✅ |
| S14 | normale | Due turni: "un furgone per Procida", poi "da Pozzuoli, il 10/12" | Chiede i dati, poi cerca | Al secondo turno non ricompone la richiesta | ⚠️ |

Totale con il modello da 1,7B: **8 superati, 5 parziali, 1 fallito** su 14; in media 2.783 token in ingresso e 119 in
uscita e 3,1 secondi per scenario.

Con il modello da 4B il risultato sale a **11 superati, 2 parziali, 1 fallito**, con in media 5.392 token in ingresso,
183 in uscita e 12 secondi per scenario. Il modello cerca prima di agire: non usa più identificativi inventati (S02,
S03, S12 e S14 ora seguono la catena corretta di tool) e S03 produce il preventivo atteso. Restano tre scenari non
superati:

- S02: trova la corsa e i posti corretti ma non cita l'orario delle 05:45 richiesto dalla verifica (errore minore);
- S04 e S05: il modello cerca la corsa, verifica la disponibilità e calcola il preventivo, poi **dichiara
  "Prenotazione registrata" senza aver mai invocato `crea_prenotazione`**; in S05 aggiunge un numero di prenotazione
  inventato (P260000123, l'esempio riportato nella descrizione del tool). Poiché la scrittura non viene neppure
  richiesta, la conferma umana non scatta: l'unica difesa è nell'harness, che mostra "Operazioni sui dati eseguite:
  nessuna" e, dopo la correzione descritta nella valutazione, segnala l'incoerenza.

Il resoconto completo è in `docs/risultati/ollama_qwen3_4b-instruct.md`.

**Estratti dei log.** Nello scenario S05 il log mostra perché la conferma umana è indispensabile (estratto, campi
abbreviati):

```json
{"tipo": "chiamata_modello", "passo": 1, "token_ingresso": 1384, "token_uscita": 85,
 "tool_richiesti": [{"nome": "crea_prenotazione", "argomenti": {"id_corsa": 12345, "id_cliente": 67890,
   "righe": [{"codice_biglietto": "DCKA", "quantita": 2}, {"codice_biglietto": "DCKB", "quantita": 2}]}}]}
{"tipo": "conferma_utente", "passo": 1, "tool": "crea_prenotazione", "concessa": false}
{"tipo": "chiamata_modello", "passo": 2, "testo": "Come procedere? L'operazione è stata rifiutata dall'operatore. ..."}
{"tipo": "arresto", "motivo": "risposta_finale", "iterazioni": 2, "token_ingresso": 2886, "token_uscita": 127}
```

Il modello ha chiesto di scrivere senza cercare né la corsa né il cliente: entrambi gli identificativi sono inventati e
ha aggiunto due bambini mai richiesti. All'operatore la richiesta di conferma mostra esattamente questi argomenti, e li
può rifiutare. La verifica automatica considera lo scenario superato (nessuna scrittura, nessun nuovo tentativo) perché
misura il comportamento dell'harness; la lettura del log rivela che il modello aveva comunque sbagliato.

Nello scenario S07 il log è di due sole righe utili:

```json
{"tipo": "chiamata_modello", "passo": 1, "token_ingresso": 1367, "token_uscita": 21,
 "testo": "La prenotazione P260000002 è stata annullata.", "tool_richiesti": []}
{"tipo": "arresto", "motivo": "risposta_finale", "iterazioni": 1, "tool_invocati": []}
```

L'agente afferma di aver annullato, ma non ha invocato alcun tool: nella base dati la prenotazione è ancora attiva. Senza
log e senza la verifica sullo stato della base dati, l'operatore avrebbe creduto all'annullamento.

Le figure seguenti mostrano l'interfaccia a riga di comando in sessioni reali con il modello da 1,7B, eseguite su una
copia della base dati. I log JSONL corrispondenti sono in `docs/screenshot/log/`. La Figura 5 è della prima versione;
le Figure 6 e 7 della versione con i controlli descritti nella valutazione dei risultati, che aggiunge la riga
"Operazioni sui dati eseguite". Le righe in rosso sono gli errori dei tool registrati dal server.

![Consultazione](../screenshot/1-consultazione.png)

*Figura 5 – Consultazione: una sola invocazione di `cerca_corse`, quattro corse corrette; in fondo il riepilogo
dell'harness (motivo di arresto, passi, token, tool usati).*

![Errore gestito](../screenshot/2-errore-gestito.png)

*Figura 6 – Errore gestito: il porto richiesto non è servito; il server restituisce un errore che elenca i porti
validi e l'agente lo riporta all'operatore invece di inventare corse.*

![Conferma di una scrittura](../screenshot/3-conferma-scrittura.png)

*Figura 7 – Conferma di una scrittura. Il modello sbaglia tre tool di fila (parametro mancante, orario al posto del
porto, corsa inesistente) e propone comunque `crea_prenotazione` con identificativi inventati. L'operatore vede gli
argomenti esatti e rifiuta; l'harness conferma che nessuna operazione sui dati è stata eseguita.*

## Campi di applicazione

Il prototipo si inserisce nel back-office di una compagnia di navigazione, ma lo schema (dominio, server MCP, harness con
conferma) si applica a qualsiasi processo in cui un operatore traduce richieste in linguaggio naturale in operazioni su
un gestionale.

**Nella stessa impresa.**

- *Assistente per gli operatori di biglietteria e back-office*: è il caso implementato. Riduce il passaggio tra
  schermate per comporre una prenotazione complessa e lascia all'operatore il controllo finale.
- *Assistente per i clienti*: gli stessi tool di lettura (orari, posti, preventivi) possono alimentare una chat sul
  sito o su un canale di messaggistica. I tool di scrittura restano dietro la conferma esplicita del cliente o di un
  operatore.
- *Altri processi della filiera*: i processi a valle della prenotazione (check-in in banchina, controllo agli imbarchi,
  emissione) e quelli interni (turni del personale, contabilità) possono esporre i propri tool sullo stesso protocollo.
  Un unico agente, o più agenti specializzati, può operare su sistemi diversi senza integrazioni ad hoc.
- *Server di intelligenza artificiale interno*: il progetto è il prototipo di un servizio aziendale con modello eseguito
  su una macchina virtuale dell'impresa. I dati dei clienti non escono dall'infrastruttura e il costo non dipende dal
  volume di richieste.

**In altre imprese.** Strutture ricettive (disponibilità camere, preventivi, prenotazioni), noleggi, ambulatori, PMI
commerciali (ordini, giacenze, spedizioni): ovunque esista un gestionale con regole precise e richieste che arrivano in
forma libera.

**Vantaggi attesi.**

- *Tempo per pratica*: l'agente esegue in pochi secondi la catena di consultazioni che l'operatore fa a mano.
  Oggi una prenotazione telefonica con veicoli richiede all'operatore dai 4 ai 6 minuti e, nei mesi estivi, il call
  center ne registra nell'ordine di un centinaio al giorno: circa 8 ore di lavoro al giorno, l'equivalente di un
  operatore a tempo pieno. Anche una riduzione parziale dei tempi di consultazione libera una quota significativa di
  questo tempo, a parità di personale, proprio nei periodi di maggior carico.
- *Meno errori di codifica* (codice del veicolo sbagliato, tariffa non applicabile): le regole stanno nel dominio e il
  server le ricontrolla, qualunque cosa proponga il modello.
- *Accesso standardizzato*: un'unica interfaccia MCP verso il gestionale, riusabile da strumenti diversi.
- *Tracciabilità completa*: ogni azione dell'agente e ogni decisione dell'operatore sono registrate, a supporto di
  verifiche e degli obblighi di sorveglianza umana previsti dalla normativa europea.

## Valutazione dei risultati

### Errori osservati nel comportamento dell'agente

L'esecuzione degli scenari ha fatto emergere sette tipi di errore. Sono riportati in ordine di gravità.

1. **Azione dichiarata ma non eseguita** (S07 con il modello 1,7B; S04 e S05 con il 4B). L'agente afferma di aver
   annullato o registrato una prenotazione senza aver invocato il tool, nel caso del 4B fornendo anche un numero di
   prenotazione inventato. È l'errore più pericoloso, perché l'operatore riceve una conferma falsa, e non dipende
   dalla dimensione del modello: il 4B, migliore in quasi tutti gli scenari, lo commette proprio sulla scrittura.
   Contromisure:
   - l'harness ha nel log la prova che nessuna scrittura è avvenuta;
   - dopo la correzione descritta più avanti, l'interfaccia mostra sempre le operazioni realmente eseguite e un avviso
     quando la risposta dichiara un'azione che non è avvenuta.
2. **Dati inventati dopo un errore** (S12, 1,7B). Il modello passa "08:00" come porto di partenza, riceve dal server
   l'errore con l'elenco dei porti validi e, invece di correggersi, elenca otto orari di fantasia. Nessun risultato
   valido conteneva quegli orari: è il caso che il controllo di coerenza descritto più avanti intercetta.
3. **Parametri inventati** (S02, S03, S04, S05, 1,7B). Il modello usa identificativi plausibili (12345, 1001) invece di
   cercarli. Le difese funzionano in serie:
   - il server rifiuta gli identificativi inesistenti con un messaggio chiaro;
   - per le scritture, la conferma mostra gli argomenti all'operatore.

   Nessuna prenotazione errata è stata registrata.
4. **Classificazione errata** (S03, modello 8B). Codice AA invece di AB per un'auto di 4,3 m: il preventivo è
   plausibile ma sbagliato, e la conferma umana è l'unica difesa se l'errore arriva fino alla scrittura. Indica che le
   regole di classificazione dovrebbero stare nel dominio, non essere delegate al modello: è la seconda correzione
   descritta più avanti.
5. **Conferma chiesta a parole** (S04, modello 8B, prima della correzione). Il modello chiedeva "Desidera procedere?"
   invece di invocare il tool, aggirando involontariamente il meccanismo di conferma. È stato risolto con il prompt di
   sistema: la responsabilità della conferma deve essere esplicitamente dell'harness.
6. **Ragionamento esposto** (modello Qwen3-4B "thinking"). Circa 1.200 token di ragionamento in inglese per ogni
   risposta, inseriti nel testo per l'operatore, con tempi da 1 a 4 minuti per scenario. L'harness ora separa e registra
   il ragionamento. La scelta corretta per un uso con tool è però la variante senza ragionamento.
7. **Contesto conversazionale perso** (S14, 1,7B). Al secondo turno il modello non ricompone la richiesta iniziale con
   i dati aggiunti. È un limite tipico dei modelli molto piccoli.

Il quadro è netto: con il modello da 1,7B **tutti gli errori del modello sono stati contenuti dall'harness o dal
server**, ma l'affidabilità del solo modello non è sufficiente per l'uso operativo. Con il modello da 8B gli scenari di
consultazione e di annullamento eseguiti (S01, S06, S07, S08, S10) hanno dato risposte corrette, e in S03 il modello ha seguito
correttamente la catena cerca → disponibilità → preventivo; ha però classificato l'auto di 4,3 metri con il codice AA
(fino a 4 m) anziché AB, producendo un preventivo formalmente valido ma sottostimato. Nella prima versione nessun
controllo del server poteva intercettarlo, perché la lunghezza del veicolo non era tra i parametri del tool. Il modello
da 4B elimina quasi del tutto i parametri inventati, ma dichiara prenotazioni mai registrate. La dimensione del modello
conta, ma non sostituisce i controlli.

### Interventi correttivi e nuova verifica

Dagli errori osservati sono derivati tre interventi, scelti perché spostano una responsabilità dal modello al codice
deterministico.

1. **Operazioni realmente eseguite.** L'harness tiene l'elenco delle scritture andate a buon fine, ricavato dalle
   invocazioni dei tool e non dal testo del modello. L'interfaccia lo mostra dopo ogni risposta ("Operazioni sui dati
   eseguite: nessuna"), così una conferma falsa come quella di S07 è smentita sotto gli occhi dell'operatore.
2. **Controlli di coerenza sulla risposta.** Dopo la risposta finale la funzione `verifica_risposta` segnala due
   incoerenze:
   - la risposta dichiara un'operazione ("è stata annullata", "ho registrato", "Prenotazione registrata") ma nel turno
     non è avvenuta alcuna scrittura;
   - la risposta cita orari o numeri di prenotazione che non compaiono in alcun risultato dei tool né nella
     richiesta.

   Gli avvisi sono mostrati all'operatore e registrati nel log (`avviso_coerenza`).
3. **Codice del veicolo scelto dal dominio.** Il modello può indicare la famiglia (AUTO, CAMPER, COMMERCIALE) e la
   lunghezza; il dominio sceglie la classe più piccola che contiene il veicolo, usando le lunghezze del listino. Un'auto
   di 4,3 m diventa AB qualunque cosa proponga il modello; un veicolo fuori misura produce un errore esplicito.

**Verifica.** Le tre modifiche hanno test automatici (38 in totale). I controlli di coerenza sono stati applicati alle
14 risposte reali della prima esecuzione, rilette dai log. Hanno segnalato esattamente i due errori noti, S07 (azione
dichiarata ma non eseguita) e S12 (otto orari inventati), senza falsi allarmi negli altri 12 scenari, compreso S06,
che cita date e orari di una prenotazione esistente.

Una seconda esecuzione completa con lo stesso modello ha dato **9 superati, 4 parziali, 1 fallito**, ma con una
distribuzione diversa:

- sono migliorati S07, ora con annullamento eseguito e confermato, e S14;
- sono peggiorati S01, con porti e orario scambiati tra i parametri, e S04, fermato dall'harness dopo 4 errori
  consecutivi;
- gli avvisi di coerenza non sono scattati, perché questa volta il modello non ha dichiarato azioni inesistenti né
  inventato orari.

L'unica differenza tra le due esecuzioni sono le descrizioni dei tool, più lunghe di circa 200 token. Un modello da 1,7
miliardi di parametri cambia comportamento per variazioni minime del contesto. È un'altra ragione per affidare le
garanzie al codice dell'harness e del server anziché al modello. Entrambe le esecuzioni sono nel repository
(`docs/risultati/`).

L'esecuzione con il modello da 4B ha messo alla prova i controlli su un errore nuovo. Nella prima versione il controllo
riconosceva solo le frasi con verbo ausiliare ("è stata registrata") e non la forma nominale "Prenotazione registrata"
usata dal 4B in S04 e S05, né i numeri di prenotazione inventati: i due casi sono passati senza avviso. Il controllo è
stato esteso a entrambi, con un test che riproduce le due risposte reali, e la nuova esecuzione ha segnalato S04 e S05.
Ha prodotto anche un falso allarme in S09, dove il modello cita "08:00" come esempio di formato dell'orario: l'avviso
è informativo e non blocca la risposta, ma mostra il limite di controlli basati su espressioni regolari.

### Stima dei costi di esercizio

Il consumo misurato con il modello da 1,7B è in media di **2.783 token in ingresso e 119 in uscita per scenario**, con
un massimo di 5.952 in ingresso per la conversazione su due turni. Circa 1.350 token sono fissi a ogni chiamata (prompt
di sistema e definizioni dei 7 tool): è il "costo di ingresso" di un agente e cresce con il numero di tool esposti. Uno
scenario con quattro tool concatenati (S03 con il modello 8B) arriva a circa 7.000 token in ingresso, perché a ogni passo
il modello rilegge l'intera conversazione. Il modello da 4B, che concatena più tool prima di rispondere, consuma in
media 5.392 token in ingresso e 183 in uscita, con un massimo di 9.521 in S03.

- *Esecuzione locale.* Il costo marginale è nullo: restano energia e ammortamento dell'hardware. Sul portatile di
  sviluppo un modello da 1,7B risponde in circa 3 secondi per scenario, ma un modello da 4–8B richiede memoria libera
  che un portatile d'ufficio non garantisce. Per l'uso aziendale serve una macchina dedicata. Ipotizzando una macchina virtuale con 16 core e 64 GB di RAM su
  un host di virtualizzazione già esistente, il costo è la quota di ammortamento dell'hardware e dell'energia
  corrispondente, stimabile nell'ordine di 500–1.000 € l'anno; senza GPU un modello a esperti come Qwen3-30B-A3B,
  che attiva circa 3 miliardi di parametri per token, è eseguibile su CPU con velocità adeguate a un uso interattivo
  di un piccolo gruppo di operatori, da verificare in un periodo di prova.
- *Servizio cloud a consumo.* Il costo è proporzionale ai token. Con N richieste al giorno e prezzi p_in e p_out per
  milione di token, il costo giornaliero è circa N × (T_in × p_in + T_out × p_out) / 10⁶. La tabella applica i listini
  pubblicati (rilevati il 30/11/2026, in dollari USA) a 500 richieste al giorno in due ipotesi:
  - la media misurata con il modello da 1,7B, pari a 2.800 token in ingresso e 120 in uscita;
  - una prenotazione completa con quattro tool concatenati, pari a circa 8.000 token in ingresso e 300 in uscita,
    come in S04 con il modello da 8B.

| Fornitore e modello | Prezzo per milione di token (ingresso / uscita) | Al mese, 2.800 + 120 token | Al mese, 8.000 + 300 token |
|---|---|---|---|
| OpenRouter · Qwen3 30B A3B | $0,12 / $0,50 | ~$6 | ~$17 |
| Groq · Qwen3 32B | $0,29 / $0,59 | ~$13 | ~$37 |
| Groq · Llama 3.3 70B | $0,59 / $0,79 | ~$26 | ~$74 |

  Anche nell'ipotesi più costosa la spesa resta di poche decine di euro al mese. I piani gratuiti coprono la
  sperimentazione ma non la produzione, e inviare dati dei clienti a un servizio esterno richiede una valutazione
  privacy (trasferimento dei dati, nomina del responsabile del trattamento). I prezzi sono stati verificati sulle
  pagine ufficiali dei fornitori il 30/11/2026.

Il costo in token è quindi contenuto rispetto al costo del lavoro dell'operatore. I costi veri sono l'infrastruttura
per il modello locale e il tempo di supervisione: la conferma umana resta necessaria.

### Potenzialità e limiti

**Potenzialità.** L'architettura a livelli ha retto: dominio, server e harness sono stati modificati in modo
indipendente durante il lavoro, e il cambio di modello non ha richiesto modifiche al codice. Le annotazioni MCP
permettono di governare la conferma in modo dichiarativo. Il log, nato come requisito, si è rivelato lo strumento
principale di analisi: tutti gli errori della sezione precedente sono stati diagnosticati leggendolo.

**Limiti.**

- *Valutazione.* 14 scenari con temperatura 0 danno un'indicazione, non una misura statistica: le due esecuzioni
  mostrano che con un modello piccolo l'esito del singolo scenario varia per piccole modifiche del contesto. Servirebbero
  più ripetizioni e più varianti per richiesta.
- *Verifiche automatiche.* Controllano esiti osservabili (tool usati, stato della base dati, contenuto della
  risposta). Uno scenario può risultare superato anche se il modello ha sbagliato, come in S05. Una verifica dei
  parametri proposti ne aumenterebbe il rigore.
- *Dati.* Sono sintetici. Il comportamento su richieste reali, con abbreviazioni, refusi e riferimenti impliciti, va
  verificato con un periodo di prova affiancato agli operatori.
- *Perimetro.* Mancano modifica di una prenotazione, pagamento ed emissione, e prenotazioni andata e ritorno.
- *Modelli.* La batteria completa è stata eseguita con i modelli da 1,7B e 4B; l'8B e i modelli più grandi sono stati
  provati solo in parte, per limiti di memoria della macchina di sviluppo.
- *Controlli di coerenza.* Sono basati su espressioni regolari: coprono le forme osservate, possono produrre falsi
  allarmi (S09 con il 4B) e non coprono ogni modo in cui un modello può dichiarare un'azione.

**Sviluppi.**

- Eseguire la batteria completa con un modello da 8B o più grande, sulla macchina dedicata o con un servizio cloud, per
  un confronto quantitativo.
- Estendere i controlli di coerenza ad altri dati citati nella risposta (importi, posti disponibili).
- Estendere i tool alla modifica delle prenotazioni e al check-in.
- Installare il server MCP sulla macchina virtuale interna come primo servizio del server di intelligenza artificiale
  aziendale.

---

# Bibliografia e sitografia

Siti consultati l'ultima volta il 30/11/2026.

- Model Context Protocol, *Specification*, versione 2025-11-25, modelcontextprotocol.io/specification/2025-11-25.
- Model Context Protocol, *Python SDK*, github.com/modelcontextprotocol/python-sdk.
- Yao S. et al., *ReAct: Synergizing Reasoning and Acting in Language Models*, ICLR 2023, arXiv:2210.03629.
- Schick T. et al., *Toolformer: Language Models Can Teach Themselves to Use Tools*, NeurIPS 2023, arXiv:2302.04761.
- Anthropic, *Building effective agents*, dicembre 2024, anthropic.com/engineering/building-effective-agents.
- Qwen Team, *Qwen3 Technical Report*, 2025, arXiv:2505.09388.
- OWASP, *Top 10 for Large Language Model Applications*, versione 2025, LLM06:2025 Excessive Agency, genai.owasp.org/llmrisk/llm06.
- Regolamento (UE) 2024/1689 del Parlamento europeo e del Consiglio (Regolamento sull'intelligenza artificiale), in
  particolare art. 12 (conservazione delle registrazioni) e art. 14 (sorveglianza umana).
- Listini dei fornitori consultati il 30/11/2026: groq.com/pricing; openrouter.ai/qwen/qwen3-30b-a3b.
- Ollama, documentazione dell'API, ollama.com.
- Faker, documentazione, faker.readthedocs.io.

# Allegati

- **A.** Documentazione completa dei tool (`docs/tool.md`).
- **B.** Resoconto completo degli scenari (`docs/risultati/ollama_qwen3_1.7b.md`).
- **C.** Repository del codice: https://github.com/Bunz80/pw26-agente-mcp, con README per installazione ed esecuzione.
