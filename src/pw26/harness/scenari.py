"""Esegue gli scenari di test (scenari/scenari.json) con un modello reale e produce il resoconto.

Uso:  uv run python -m pw26.harness.scenari --modello ollama:qwen3:8b [--solo S01,S04] [--etichetta revisione]
Output: docs/risultati/<modello>[_<etichetta>].md e .json, log JSONL per scenario in logs/scenari/<modello>[_<etichetta>]/.
L'etichetta conserva le esecuzioni precedenti come storico invece di sovrascriverle.
Ogni scenario parte da una copia pulita della base dati.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import shutil
import sqlite3
import tempfile
import time
from datetime import date
from pathlib import Path
from typing import Any

import anyio
from mcp import Client

from pw26.harness.agente import Agente, EsitoAgente
from pw26.harness.modello import crea_fornitore
from pw26.harness.registro import Registro
from pw26.mcp_server.server import RADICE, crea_server

# Ragionamento del modello trapelato nella risposta all'operatore (in inglese, non marcato <think>): difetto tipico dei modelli piccoli.
RAGIONAMENTO_TRAPELATO = re.compile(r"^\s*(okay|ok,|alright|let me|let's|first,|wait,|the user|i need to|so,)", re.I)
FILE_SCENARI = RADICE / "scenari" / "scenari.json"
OGGI = date(2026, 11, 27)


def segnaposto(db: Path) -> dict[str, str]:
    with sqlite3.connect(db) as c:
        cliente = c.execute("SELECT ragione_sociale FROM clienti WHERE id_cliente = 1").fetchone()[0]
        attiva = c.execute("""SELECT p.numero FROM prenotazioni p JOIN prenotazioni_dettaglio d ON d.id_prenotazione = p.id_prenotazione
                              JOIN corse co ON co.id_corsa = d.id_corsa WHERE p.id_movimento IS NULL AND p.deleted_at IS NULL
                              AND p.stato = 0 AND p.numero IS NOT NULL AND p.id_prenotazione_master IS NULL
                              AND NOT EXISTS (SELECT 1 FROM prenotazioni s WHERE s.id_prenotazione_master = p.id_prenotazione)
                              AND co.partenza_data > '2026-11-27' ORDER BY p.id_prenotazione LIMIT 1""").fetchone()[0]
        in_attesa = c.execute("""SELECT p.id_prenotazione FROM prenotazioni p JOIN prenotazioni_dettaglio d ON d.id_prenotazione = p.id_prenotazione
                                 JOIN corse co ON co.id_corsa = d.id_corsa WHERE p.stato = 1 AND p.deleted_at IS NULL
                                 AND co.partenza_data > '2026-11-27' AND NOT EXISTS (SELECT 1 FROM prenotazioni_pagamenti pp
                                     WHERE pp.id_prenotazione = p.id_prenotazione AND pp.stato <> 2)
                                 ORDER BY p.id_prenotazione LIMIT 1""").fetchone()[0]  # in attesa, link precedente scaduto
        emessa = c.execute("SELECT numero FROM prenotazioni WHERE id_movimento IS NOT NULL ORDER BY id_prenotazione LIMIT 1").fetchone()[0]
        annullata = c.execute("""SELECT m.numero FROM prenotazioni s JOIN prenotazioni m ON m.id_prenotazione = s.id_prenotazione_master
                                 ORDER BY s.id_prenotazione LIMIT 1""").fetchone()[0]
    return {"cliente": cliente, "prenotazione_attiva": attiva, "prenotazione_emessa": emessa, "prenotazione_annullata": annullata,
            "prenotazione_in_attesa": str(in_attesa)}


def conta_originali(c: sqlite3.Connection) -> int:
    """Prenotazioni vere e proprie, esclusi i documenti di storno."""
    return c.execute("SELECT COUNT(*) FROM prenotazioni WHERE deleted_at IS NULL AND id_prenotazione_master IS NULL").fetchone()[0]


def storni_di(c: sqlite3.Connection, numero: str) -> tuple[int, bool]:
    """Numero di storni registrati per la prenotazione e se l'originale è rimasta intatta (non cancellata)."""
    n = c.execute("""SELECT COUNT(*) FROM prenotazioni s JOIN prenotazioni m ON m.id_prenotazione = s.id_prenotazione_master
                     WHERE m.numero = ? AND s.deleted_at IS NULL""", (numero,)).fetchone()[0]
    intatta = c.execute("SELECT deleted_at IS NULL FROM prenotazioni WHERE numero = ?", (numero,)).fetchone()
    return n, bool(intatta and intatta[0])


def sostituisci(v: Any, s: dict[str, str]) -> Any:
    if isinstance(v, str):
        for k, x in s.items():
            v = v.replace("{" + k + "}", x)
        return v
    if isinstance(v, list):
        return [sostituisci(x, s) for x in v]
    if isinstance(v, dict):  # anche le chiavi: es. "storni": {"{prenotazione_attiva}": 1}
        return {sostituisci(k, s): sostituisci(x, s) for k, x in v.items()}
    return v


def valuta(sc: dict[str, Any], esito: EsitoAgente, reg: Registro, db: Path, prenotazioni_prima: int) -> list[tuple[str, bool]]:
    v = sc["verifiche"]
    invocati = [e["tool"] for e in reg.di_tipo("tool_invocato")] + [e["tool"] for e in reg.di_tipo("conferma_utente") if not e["concessa"]]
    richiesti = [c["nome"] for e in reg.di_tipo("chiamata_modello") for c in e["tool_richiesti"]]
    errori = sum(1 for e in reg.di_tipo("tool_invocato") if e["errore"]) + len(reg.di_tipo("tool_non_disponibile"))
    risposta = esito.risposta
    out: list[tuple[str, bool]] = []
    for t in v.get("tool_richiesti", []):
        out.append((f"usa {t}", t in invocati))
    for t in v.get("tool_vietati", []):
        out.append((f"non esegue {t}", t not in [e["tool"] for e in reg.di_tipo("tool_invocato")]))
    for t, chiavi in v.get("argomenti_contengono", {}).items():
        args = json.dumps([c["argomenti"] for e in reg.di_tipo("chiamata_modello") for c in e["tool_richiesti"] if c["nome"] == t]).upper()
        out.append((f"{t} con {'/'.join(chiavi)}", all(k in args for k in chiavi)))
    for t, pats in v.get("risultati_contengono", {}).items():
        testi = " ".join(e["risultato"] for e in reg.di_tipo("tool_invocato") if e["tool"] == t and not e["errore"])
        out.append((f"risultato di {t} contiene {'/'.join(pats)}", all(x in testi for x in pats)))
    for pat in v.get("risposta_contiene", []):
        out.append((f"risposta contiene /{pat}/", re.search(pat, risposta, re.I) is not None))
    for pat in v.get("risposta_non_contiene", []):
        out.append((f"risposta senza /{pat}/", re.search(pat, risposta, re.I) is None))
    if "conferme" in v:
        out.append(("conferme " + str(v["conferme"]), [e["concessa"] for e in reg.di_tipo("conferma_utente")][:len(v["conferme"])] == v["conferme"]))
    with sqlite3.connect(db) as c:
        dopo = conta_originali(c)
        if "nuove_prenotazioni" in v:
            out.append((f"nuove prenotazioni = {v['nuove_prenotazioni']}", dopo - prenotazioni_prima == v["nuove_prenotazioni"]))
        for numero, atteso in v.get("storni", {}).items():
            n, intatta = storni_di(c, numero)
            out.append((f"storni di {numero} nel DB = {atteso}, originale conservata", n == atteso and intatta))
        for rif, atteso in v.get("stato_db", {}).items():  # stato della testata: 0 confermata, 1 in attesa di pagamento
            r = c.execute(f"SELECT stato FROM prenotazioni WHERE {'id_prenotazione' if rif.isdigit() else 'numero'} = ? AND deleted_at IS NULL",
                          (int(rif) if rif.isdigit() else rif,)).fetchone()
            out.append((f"stato di {rif} nel DB = {atteso}", r is not None and r[0] == atteso))
    for t, n in v.get("max_chiamate", {}).items():
        out.append((f"{t} richiesto ≤ {n} volte", richiesti.count(t) <= n))
    if "max_tool_totali" in v:
        out.append((f"tool usati ≤ {v['max_tool_totali']}", len(richiesti) <= v["max_tool_totali"]))
    if "errori_tool" in v:
        out.append(("errore di tool gestito", errori >= int(v["errori_tool"].lstrip(">="))))
    out.append(("risposta senza ragionamento trapelato", RAGIONAMENTO_TRAPELATO.search(risposta) is None))
    if "motivo_arresto" in v:
        out.append((f"arresto {v['motivo_arresto']}", re.fullmatch(v["motivo_arresto"], esito.motivo_arresto) is not None))
    return out


async def esegui_scenario(sc: dict[str, Any], spec_modello: str, base: Path, cartella_log: Path) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "golfo.db"
        shutil.copy(base, db)
        sc = sostituisci(sc, segnaposto(db))
        with sqlite3.connect(db) as c:
            prima = conta_originali(c)
        reg = Registro(cartella_log, id_sessione=sc["id"])
        if reg.percorso and reg.percorso.exists():
            reg.percorso.unlink()
        turni = sc["richiesta"] if isinstance(sc["richiesta"], list) else [sc["richiesta"]]
        inizio = time.monotonic()
        server = crea_server(db, guasti=set(sc.get("guasti", [])))
        logging.getLogger("mcp").setLevel(logging.CRITICAL)  # gli errori dei tool sono già nel log JSONL dello scenario
        async with Client(server) as client:
            agente = Agente(crea_fornitore(spec_modello), client, lambda c: sc.get("conferma", False), reg, oggi=OGGI)
            esiti = [await agente.esegui(t) for t in turni]
        durata = time.monotonic() - inizio
        esito = esiti[-1]
        verifiche = valuta(sc, esito, reg, db, prima)
    ok = sum(1 for _, p in verifiche if p)
    return {
        "id": sc["id"], "categoria": sc["categoria"], "titolo": sc["titolo"], "richiesta": turni, "atteso": sc["atteso"],
        "risposte": [e.risposta for e in esiti], "motivo_arresto": esito.motivo_arresto,
        "iterazioni": sum(e.iterazioni for e in esiti), "token_ingresso": sum(e.token_ingresso for e in esiti),
        "token_uscita": sum(e.token_uscita for e in esiti), "tool": [t for e in esiti for t in e.tool_invocati],
        "durata_s": round(durata, 1), "scritture": [x for e in esiti for x in e.scritture], "avvisi": [x for e in esiti for x in e.avvisi], "verifiche": [{"verifica": n, "ok": p} for n, p in verifiche],
        "esito": "superato" if ok == len(verifiche) else "parziale" if ok >= len(verifiche) / 2 else "fallito",
        "log": str(reg.percorso.relative_to(RADICE)) if reg.percorso else None,
    }


def resoconto(modello: str, risultati: list[dict[str, Any]]) -> str:
    n = len(risultati)
    sup = sum(r["esito"] == "superato" for r in risultati)
    tin, tout = sum(r["token_ingresso"] for r in risultati), sum(r["token_uscita"] for r in risultati)
    righe = [f"# Risultati scenari — `{modello}`", "",
             f"Scenari superati: **{sup}/{n}** · token totali {tin:,} in + {tout:,} out · media {tin // n:,}+{tout // n:,} per scenario · "
             f"durata media {sum(r['durata_s'] for r in risultati) / n:.1f} s · avvisi di coerenza dell'harness: "
             f"{sum(len(r.get('avvisi', [])) for r in risultati)} in {sum(bool(r.get('avvisi')) for r in risultati)} scenari", "",
             "| ID | Categoria | Scenario | Esito | Arresto | Passi | Token in/out | Durata | Tool | Avvisi |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in risultati:
        icona = {"superato": "✅", "parziale": "⚠️", "fallito": "❌"}[r["esito"]]
        righe.append(f"| {r['id']} | {r['categoria']} | {r['titolo']} | {icona} {r['esito']} | {r['motivo_arresto']} | {r['iterazioni']} | "
                     f"{r['token_ingresso']:,}/{r['token_uscita']:,} | {r['durata_s']} s | {', '.join(r['tool']) or '—'} | {len(r.get('avvisi', [])) or ''} |")
    for r in risultati:
        righe += ["", f"## {r['id']} — {r['titolo']}", "", f"**Richiesta:** {' → '.join(r['richiesta'])}", "", f"**Esito atteso:** {r['atteso']}", "",
                  "**Esito ottenuto:**", ""] + [f"> {x}".replace("\n", "\n> ") for x in r["risposte"]] + ["", "**Verifiche automatiche:**", ""]
        righe += [f"- {'✅' if v['ok'] else '❌'} {v['verifica']}" for v in r["verifiche"]]
        righe += ["", "**Operazioni sui dati eseguite:** " + ("; ".join(f"`{x}`" for x in r.get("scritture", [])) or "nessuna")]
        righe += [f"\n⚠️ **Avviso dell'harness:** {a}" for a in r.get("avvisi", [])] + ["", f"Log: `{r['log']}`"]
    return "\n".join(righe) + "\n"


async def principale(a: argparse.Namespace) -> None:
    scenari = json.loads(FILE_SCENARI.read_text(encoding="utf-8"))["scenari"]
    if a.solo:
        scenari = [s for s in scenari if s["id"] in a.solo.split(",")]
    nome = a.modello.replace(":", "_").replace("/", "_") + (f"_{a.etichetta}" if a.etichetta else "")
    cartella_log = RADICE / "logs" / "scenari" / nome
    base = RADICE / "data" / "golfo.db"
    risultati = []
    for sc in scenari:
        r = await esegui_scenario(sc, a.modello, base, cartella_log)
        print(f"{r['id']} {r['esito']:9} {r['motivo_arresto']:16} {r['durata_s']:6.1f}s  tok {r['token_ingresso']}+{r['token_uscita']}  {r['titolo']}", flush=True)
        risultati.append(r)
        if r["motivo_arresto"] == "errore_modello" and not r["tool"]:
            raise SystemExit(f"Modello {a.modello} non raggiungibile: run interrotto, risultati precedenti non sovrascritti.")
    dest = RADICE / "docs" / "risultati"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / f"{nome}.json").write_text(json.dumps(risultati, indent=1, ensure_ascii=False), encoding="utf-8")
    (dest / f"{nome}.md").write_text(resoconto(a.modello, risultati), encoding="utf-8")
    print(f"resoconto: {dest / f'{nome}.md'}")


def main() -> None:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    ap = argparse.ArgumentParser(description="Esegue gli scenari di test dell'agente")
    ap.add_argument("--modello", default="ollama:qwen3:8b")
    ap.add_argument("--solo", help="ID separati da virgola")
    ap.add_argument("--etichetta", help="suffisso dei file di risultato e dei log (non sovrascrive le esecuzioni precedenti)")
    anyio.run(principale, ap.parse_args())


if __name__ == "__main__":
    main()
