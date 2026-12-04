"""Impagina docs/relazione/PW26_relazione.md (o --sorgente) nel template ufficiale del Project Work (PW26_template.docx).

Uso:  uv run --with python-docx python docs/relazione/impagina.py [--template ../PW26_template.docx] [--sorgente F.md --uscita F.docx]
Output: docs/relazione/PW26_relazione.docx (i segnaposto ⟦...⟧ restano evidenziati in giallo).
PDF:    soffice --headless --convert-to pdf docs/relazione/PW26_relazione.docx --outdir docs/relazione

Gestisce il sottoinsieme di Markdown usato nella relazione: titoli ###, paragrafi, elenchi puntati e numerati (anche
annidati), tabelle, blocchi di codice, immagini (si usa il .png accanto a un .svg), grassetto, corsivo e `codice`.
"""

from __future__ import annotations

import argparse
import re
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

LARGHEZZA_TABELLE_CM = 16.0
AUTORE = "Salvatore Pisani"

QUI = Path(__file__).resolve().parent
FONT = "Times New Roman"
MONO = "Courier New"

# riga della tabella del template (colonna 1) per i dati del frontespizio
FRONTESPIZIO = {"Nome e Cognome": 4, "Numero di matricola": 5, "Tema n.": 6, "Titolo del tema": 7, "Traccia del PW n.": 8,
                "Titolo della traccia": 9, "Titolo dell'elaborato": 10}
# riga del template (celle unite) per ogni sezione
SEZIONI = {"Utilizzo delle conoscenze e abilità derivate dal percorso di studio": 13,
           "Fasi di lavoro e relativi tempi di implementazione per la predisposizione dell'elaborato": 15,
           "Risorse e strumenti impiegati": 17, "Obiettivi del progetto": 20, "Contestualizzazione": 22,
           "Descrizione dei principali aspetti progettuali": 24, "Campi di applicazione": 26, "Valutazione dei risultati": 28}
CODA = ["Bibliografia e sitografia", "Allegati"]  # dopo la tabella

INLINE = re.compile(r"(\*\*.+?\*\*|`[^`]+`|⟦.+?⟧|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*]))")


def stile_run(run, dim: float = 12, mono: bool = False) -> None:
    run.font.name = MONO if mono else FONT
    run.font.size = Pt(dim)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), run.font.name)


def testo_inline(p, testo: str, dim: float = 12, grassetto: bool = False, corsivo: bool = False) -> None:
    for pezzo in INLINE.split(testo):
        if not pezzo:
            continue
        mono = evid = False
        b, i = grassetto, corsivo
        if pezzo.startswith("**") and pezzo.endswith("**"):
            pezzo, b = pezzo[2:-2], True
        elif pezzo.startswith("`") and pezzo.endswith("`"):
            pezzo, mono = pezzo[1:-1], True
        elif pezzo.startswith("⟦"):
            evid = True
        elif pezzo.startswith("*") and pezzo.endswith("*") and len(pezzo) > 2:
            pezzo, i = pezzo[1:-1], True
        r = p.add_run(pezzo)
        stile_run(r, dim - 1 if mono else dim, mono)
        r.bold, r.italic = b, i
        if evid:
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW


def formato(p, allinea=WD_ALIGN_PARAGRAPH.JUSTIFY, sinistra: float = 0, prima: float = 0, dopo: float = 6) -> None:
    f = p.paragraph_format
    f.alignment, f.left_indent, f.space_before, f.space_after, f.line_spacing = allinea, Cm(sinistra), Pt(prima), Pt(dopo), 1.15
    f.widow_control = True  # niente righe isolate a inizio o fine pagina


def sfondo(p, colore: str = "F2F2F2") -> None:
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"), shd.set(qn("w:color"), "auto"), shd.set(qn("w:fill"), colore)
    p._p.get_or_add_pPr().append(shd)


def bordi(tabella) -> None:
    tblPr = tabella._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for lato in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{lato}")
        e.set(qn("w:val"), "single"), e.set(qn("w:sz"), "4"), e.set(qn("w:color"), "999999")
        b.append(e)
    tblPr.append(b)


def blocchi(righe: list[str]) -> list[tuple[str, object]]:
    """Divide le righe di una sezione in blocchi tipizzati."""
    out: list[tuple[str, object]] = []
    i = 0
    while i < len(righe):
        r = righe[i]
        if not r.strip() or r.strip() == "---":
            i += 1
        elif r.startswith("```"):
            j = i + 1
            while not righe[j].startswith("```"):
                j += 1
            out.append(("codice", righe[i + 1:j]))
            i = j + 1
        elif r.startswith("|"):
            j = i
            while j < len(righe) and righe[j].startswith("|"):
                j += 1
            celle = [[c.strip() for c in x.strip().strip("|").split("|")] for x in righe[i:j]]
            out.append(("tabella", [c for c in celle if not all(re.fullmatch(r":?-+:?", x) for x in c)]))
            i = j
        elif r.startswith("!["):
            out.append(("immagine", re.search(r"\]\(([^)]+)\)", r).group(1)))
            i += 1
        elif r.startswith("### ") or r.startswith("#### "):
            out.append(("titolo" if r.startswith("### ") else "sottotitolo", r.lstrip("#").strip()))
            i += 1
        elif re.match(r"\s*(- |\d+\. )", r):
            voci = []
            while i < len(righe) and (re.match(r"\s*(- |\d+\. )", righe[i]) or (righe[i].startswith("  ") and righe[i].strip())
                                      or (not righe[i].strip() and i + 1 < len(righe) and re.match(r"\s+(- |\d+\. )|\s{3}\S", righe[i + 1]))):
                x = righe[i]
                if not x.strip():
                    i += 1
                    continue
                m = re.match(r"(\s*)(- |\d+\. )(.*)", x)
                if m:
                    voci.append([len(m.group(1)) // 3, m.group(2).strip(), m.group(3)])
                else:  # continuazione della voce precedente
                    voci[-1][2] += " " + x.strip()
                i += 1
            out.append(("elenco", voci))
        else:
            j = i
            while j < len(righe) and righe[j].strip() and not re.match(r"\s*(- |\d+\. )|```|\||!\[|###", righe[j]):
                j += 1
            out.append(("paragrafo", " ".join(x.strip() for x in righe[i:max(j, i + 1)])))
            i = max(j, i + 1)
    return out


def scrivi(contenitore, righe: list[str], larghezza_cm: float) -> None:
    for tipo, dati in blocchi(righe):
        if tipo == "paragrafo":
            p = contenitore.add_paragraph()
            didascalia = dati.startswith("*Figura")
            testo_inline(p, dati.strip("*") if didascalia else dati, 10 if didascalia else 12, corsivo=didascalia)
            formato(p, WD_ALIGN_PARAGRAPH.CENTER if didascalia else WD_ALIGN_PARAGRAPH.JUSTIFY, dopo=10 if didascalia else 6)
        elif tipo == "titolo":
            p = contenitore.add_paragraph()
            testo_inline(p, dati, 12.5, grassetto=True)
            formato(p, WD_ALIGN_PARAGRAPH.LEFT, prima=8, dopo=4)
            p.paragraph_format.keep_with_next = True
        elif tipo == "sottotitolo":
            p = contenitore.add_paragraph()
            testo_inline(p, dati, 12, grassetto=True, corsivo=True)
            formato(p, WD_ALIGN_PARAGRAPH.LEFT, prima=6, dopo=3)
            p.paragraph_format.keep_with_next = True
        elif tipo == "elenco":
            for livello, segno, testo in dati:
                p = contenitore.add_paragraph()
                testo_inline(p, ("• " if segno == "-" else segno + " ") + testo)
                formato(p, sinistra=0.6 + 0.6 * livello, dopo=3)
                p.paragraph_format.first_line_indent = Cm(-0.45)
        elif tipo == "codice":
            p = contenitore.add_paragraph()
            for k, riga in enumerate(dati):
                r = p.add_run(riga)
                stile_run(r, 8, mono=True)
                if k < len(dati) - 1:
                    r.add_break()
            formato(p, WD_ALIGN_PARAGRAPH.LEFT, dopo=8)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.keep_together = len(dati) <= 40  # i blocchi brevi non si spezzano tra due pagine
            sfondo(p)
        elif tipo == "tabella":
            t = contenitore.add_table(rows=len(dati), cols=len(dati[0]))
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            larghezza_colonna = Cm(LARGHEZZA_TABELLE_CM / len(dati[0]))
            for colonna in t.columns:
                colonna.width = larghezza_colonna
                for cella in colonna.cells:
                    cella.width = larghezza_colonna
            tblPr = t._tbl.tblPr
            for vecchio in tblPr.findall(qn("w:tblW")):
                tblPr.remove(vecchio)
            tblW = OxmlElement("w:tblW")
            tblW.set(qn("w:w"), str(round(LARGHEZZA_TABELLE_CM * 567))), tblW.set(qn("w:type"), "dxa")
            tblPr.append(tblW)
            bordi(t)
            for ri, riga_tab in enumerate(t.rows):  # una riga non si spezza tra due pagine; l'intestazione si ripete
                trPr = riga_tab._tr.get_or_add_trPr()
                trPr.append(OxmlElement("w:cantSplit"))
                if ri == 0:
                    trPr.append(OxmlElement("w:tblHeader"))
            for ri, riga in enumerate(dati):
                for ci, valore in enumerate(riga[:len(dati[0])]):
                    c = t.cell(ri, ci)
                    p = c.paragraphs[0]
                    testo_inline(p, valore, 9.5, grassetto=ri == 0)
                    formato(p, WD_ALIGN_PARAGRAPH.LEFT, dopo=0)
                    p.paragraph_format.line_spacing = 1.0
                    p.paragraph_format.keep_with_next = ri < min(2, len(dati) - 1)  # intestazione e prima riga insieme al titolo
                    if ri == 0:
                        tcPr = c._tc.get_or_add_tcPr()
                        shd = OxmlElement("w:shd")
                        shd.set(qn("w:val"), "clear"), shd.set(qn("w:fill"), "E7EEF7")
                        tcPr.append(shd)
            contenitore.add_paragraph().paragraph_format.space_after = Pt(2)
        elif tipo == "immagine":
            percorso = (QUI / dati).resolve()
            png = percorso.with_suffix(".png")
            p = contenitore.add_paragraph()
            p.add_run().add_picture(str(png), width=Cm(larghezza_cm))
            formato(p, WD_ALIGN_PARAGRAPH.CENTER, prima=6, dopo=2)
            p.paragraph_format.keep_with_next = True


def sezioni(md: str) -> dict[str, list[str]]:
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)
    out: dict[str, list[str]] = {}
    attuale = None
    for riga in md.splitlines():
        m = re.match(r"#{1,2} (.+)", riga)
        if m and not riga.startswith("###"):
            attuale = m.group(1).strip()
            out[attuale] = []
        elif attuale:
            out[attuale].append(riga)
    return out


def numera_pagine(doc: Document) -> None:
    """Numero di pagina centrato nel piè di pagina (campo PAGE, aggiornato da Word/LibreOffice)."""
    piedi = [piede for sezione in doc.sections for piede in (sezione.footer, sezione.even_page_footer)]  # il template distingue pari e dispari
    for piede in piedi:
        piede.is_linked_to_previous = False
        p = piede.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run()
        run.font.size = Pt(10)
        for tipo, testo in (("begin", None), (None, " PAGE "), ("separate", None), (None, "1"), ("end", None)):
            if tipo:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tipo)
            elif testo.strip() == "PAGE":
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = testo
            else:
                el = OxmlElement("w:t")
                el.text = testo
            run._element.append(el)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", default=str(QUI.parents[2] / "PW26_template.docx"))
    ap.add_argument("--sorgente", default=str(QUI / "PW26_relazione.md"))
    ap.add_argument("--uscita", default=str(QUI / "PW26_relazione.docx"))
    a = ap.parse_args()
    sez = sezioni(Path(a.sorgente).read_text(encoding="utf-8"))
    doc = Document(a.template)
    tab = doc.tables[0]

    for riga in sez["Frontespizio"]:
        m = re.match(r"- \*\*(.+?):\*\* (.+)", riga)
        if m and m.group(1) in FRONTESPIZIO:
            c = tab.rows[FRONTESPIZIO[m.group(1)]].cells[1]
            p = c.paragraphs[0]
            for r in list(p.runs):
                r._element.getparent().remove(r._element)
            testo_inline(p, m.group(2))
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for titolo, ri in SEZIONI.items():
        c = tab.rows[ri].cells[0]
        for p in list(c.paragraphs):
            p._p.getparent().remove(p._p)
        mar = OxmlElement("w:tcMar")
        for lato in ("top", "left", "bottom", "right"):
            e = OxmlElement(f"w:{lato}")
            e.set(qn("w:w"), "60" if lato in ("top", "bottom") else "170"), e.set(qn("w:type"), "dxa")
            mar.append(e)
        c._tc.get_or_add_tcPr().append(mar)
        scrivi(c, sez[titolo], 15.5)
        if not c.paragraphs:
            c.add_paragraph()

    for titolo in CODA:
        p = doc.add_paragraph()
        testo_inline(p, titolo.upper(), 13, grassetto=True)
        formato(p, WD_ALIGN_PARAGRAPH.LEFT, prima=14, dopo=6)
        scrivi(doc, sez[titolo], 15.5)

    proprieta = doc.core_properties
    adesso = datetime.now(timezone.utc).replace(microsecond=0)
    proprieta.author = proprieta.last_modified_by = AUTORE
    proprieta.title = "Project Work PW 26"
    proprieta.created = proprieta.created if proprieta.author == AUTORE and proprieta.created.year >= 2026 else adesso
    proprieta.modified = adesso
    numera_pagine(doc)
    doc.save(a.uscita)
    parole = sum(len(re.sub(r"```.*?```", "", "\n".join(sez[t]), flags=re.S).split()) for t in list(SEZIONI) + CODA)
    print(f"scritto {a.uscita} · circa {parole:,} parole (esclusi codice e frontespizio)")


if __name__ == "__main__":
    main()
