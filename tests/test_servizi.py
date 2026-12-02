from pathlib import Path

import pytest

from pw26.backend.pagamenti import GatewaySimulato
from pw26.backend.servizi import Biglietteria, ErroreDominio, RigaRichiesta


def corsa_prenotabile(b: Biglietteria) -> int:
    for giorno in ("2026-12-05", "2026-12-12", "2026-12-19"):
        for c in b.cerca_corse("Pozzuoli", "Ischia", giorno):
            if c.stato == "regolare":
                try:
                    b.preventivo(c.id_corsa, [RigaRichiesta(codice_biglietto="DCKA", quantita=2)])
                    return c.id_corsa
                except ErroreDominio:
                    continue
    pytest.fail("nessuna corsa prenotabile trovata")


def test_cerca_corse_per_nome_porto(db_base: Path) -> None:
    corse = Biglietteria(db_base).cerca_corse("pozzuoli", "ISCHIA", "2026-12-05")
    assert corse and all("Pozzuoli" in c.tratta and "Ischia" in c.tratta for c in corse)
    assert [c.ora for c in corse] == sorted(c.ora for c in corse)


def test_cerca_corse_senza_arrivo_e_oggi_solo_non_partite(db_base: Path) -> None:
    from datetime import datetime
    b = Biglietteria(db_base, adesso=lambda: datetime(2026, 12, 5, 12, 0))
    tutte = b.cerca_corse("Pozzuoli", None, "2026-12-05", "00:00")
    assert len({c.tratta for c in tutte}) > 1  # più destinazioni dallo stesso porto
    oggi = b.cerca_corse("Pozzuoli", None, "2026-12-05")
    assert oggi and all(c.ora >= "12:00" for c in oggi) and len(oggi) < len(tutte)


def test_collegamento_inesistente_indica_le_destinazioni(db_base: Path) -> None:
    with pytest.raises(ErroreDominio, match="Nessun collegamento da NAPOLI a POZZUOLI. Destinazioni da NAPOLI: .*ISCHIA"):
        Biglietteria(db_base).cerca_corse("Napoli", "Pozzuoli", "2026-12-05")


def test_porto_sconosciuto_elenca_quelli_validi(db_base: Path) -> None:
    with pytest.raises(ErroreDominio, match="Porti serviti: .*PROCIDA"):
        Biglietteria(db_base).cerca_corse("Capri", "Ischia", "2026-12-05")


def test_data_non_valida(db_base: Path) -> None:
    with pytest.raises(ErroreDominio, match="AAAA-MM-GG"):
        Biglietteria(db_base).cerca_corse("Pozzuoli", "Ischia", "5 dicembre")


def test_preventivo_somma_righe(db_base: Path) -> None:
    b = Biglietteria(db_base)
    p = b.preventivo(corsa_prenotabile(b), [RigaRichiesta(codice_biglietto="DCKA", quantita=2), RigaRichiesta(codice_biglietto="AA", quantita=1)])
    assert p.totale == round(sum(r.importo for r in p.righe), 2) and p.totale > 0
    assert p.righe[0].importo == round(p.righe[0].prezzo_unitario * 2, 2)


def test_biglietto_inesistente(db_base: Path) -> None:
    b = Biglietteria(db_base)
    with pytest.raises(ErroreDominio, match="non vendibile"):
        b.preventivo(corsa_prenotabile(b), [RigaRichiesta(codice_biglietto="XYZ", quantita=1)])


def test_crea_e_annulla_prenotazione_aggiorna_disponibilita(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    id_corsa = corsa_prenotabile(b)
    prima = {s.sezione: s.occupati for s in b.disponibilita(id_corsa)}
    cliente = b.cerca_clienti("esempio.test")[0]
    p = b.crea_prenotazione(id_corsa, cliente.id_cliente, [RigaRichiesta(codice_biglietto="DCKA", quantita=2)])
    assert p.stato == "in attesa di pagamento" and p.numero is None and p.totale > 0
    assert sum(s.occupati for s in b.disponibilita(id_corsa)) == pytest.approx(sum(prima.values()))  # in attesa: nessun posto occupato
    esito = GatewaySimulato(b).paga(b.genera_link_pagamento(p.id_prenotazione).link)
    p = b.dettaglio_prenotazione(esito.numero)
    assert p.stato == "confermata" and p.pagamento.stato == "ricevuto" and p.pagato == p.totale
    dopo = {s.sezione: s.occupati for s in b.disponibilita(id_corsa)}
    assert sum(dopo.values()) == pytest.approx(sum(prima.values()) + 2)
    annullata = b.annulla_prenotazione(p.numero)
    assert annullata.stato == "annullata" and annullata.annullamento.importo == -p.totale
    assert sum(s.occupati for s in b.disponibilita(id_corsa)) == pytest.approx(sum(prima.values()))
    with pytest.raises(ErroreDominio, match="già annullata"):
        b.annulla_prenotazione(p.numero)


def test_capacita_superata_rifiutata(db_copia: Path) -> None:
    b = Biglietteria(db_copia)
    id_corsa = corsa_prenotabile(b)
    cliente = b.cerca_clienti("esempio.test")[0]
    with pytest.raises(ErroreDominio, match="Posti insufficienti"):
        for _ in range(30):  # le prenotazioni occupano posti solo dopo il pagamento e la conferma
            p = b.crea_prenotazione(id_corsa, cliente.id_cliente, [RigaRichiesta(codice_biglietto="DCKA", quantita=50)])
            GatewaySimulato(b).paga(b.genera_link_pagamento(p.id_prenotazione).link)


def test_ricerca_cliente_troppo_corta(db_base: Path) -> None:
    with pytest.raises(ErroreDominio, match="almeno 3"):
        Biglietteria(db_base).cerca_clienti("ab")


def test_capacita_zero_significa_illimitata(db_base: Path) -> None:
    b = Biglietteria(db_base)
    sezioni = b.disponibilita(corsa_prenotabile(b))
    assert all((s.capacita is None) == (s.liberi is None) for s in sezioni)
    assert all(s.liberi is None or s.liberi >= 0 for s in sezioni)


def test_codice_veicolo_scelto_dal_dominio_in_base_alla_lunghezza(db_copia):
    from pw26.backend.servizi import Biglietteria, ErroreDominio, RigaRichiesta
    b = Biglietteria(db_copia)
    codice = lambda f, l: b.risolvi_codice(RigaRichiesta(codice_biglietto=f, quantita=1, lunghezza_m=l)).codice_biglietto
    assert codice("AUTO", 3.9) == "AA"
    assert codice("auto", 4.3) == "AB"   # l'errore AA/AB osservato con il modello da 8B
    assert codice("AUTO", 4.8) == "AC"
    assert codice("COMMERCIALE", 7.2) == "C075"
    assert codice("DCKA", None) == "DCKA"  # i codici espliciti restano invariati
    with pytest.raises(ErroreDominio, match="lunghezza"):
        codice("AUTO", None)
    with pytest.raises(ErroreDominio, match="Nessuna classe"):
        codice("AUTO", 6.5)
