-- Schema derivato dal nucleo di un gestionale di biglietteria (32 tabelle); tipi tradotti per SQLite.
-- biglietti_tratte_ive e tratte_parametri_annullamento sono state aggiunte nella revisione (IVA per biglietto e tratta,
-- parametri delle penali di annullamento), limitate alle colonne usate dal prototipo.
-- Nessun dato reale: le righe transazionali sono sintetiche (vedi genera.py).

CREATE TABLE biglietti (
    id_biglietto INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_tipologia_passeggero INTEGER NOT NULL DEFAULT 0,  -- int(11)
    codice TEXT NOT NULL DEFAULT '',  -- varchar(30)
    unita_allocata REAL NOT NULL DEFAULT 0,  -- float
    flag_attivo INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    lunghezza_min REAL,  -- double(8,2)
    lunghezza_max REAL,  -- double(8,2)
    larghezza_min REAL,  -- double(8,2)
    larghezza_max REAL,  -- double(8,2)
    altezza_min REAL,  -- double(8,2)
    altezza_max REAL,  -- double(8,2)
    quantita_min_per_esclusivo INTEGER,  -- int(11)
    modulo_stampa_a TEXT,  -- varchar(30)
    modulo_stampa_b TEXT,  -- varchar(30)
    flag_ar_obbligatorio INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    ordine INTEGER,  -- int(11)
    gruppo INTEGER,  -- tinyint(1)
    flag_attivo_web INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    created_at TEXT,  -- timestamp
    cumulativo INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    flag_prevendita_obbligatorio INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    quantita_max_per_esclusivo INTEGER,  -- tinyint(1)
    descrittivo INTEGER  -- tinyint(1)
);

CREATE TABLE biglietti_testi (
    id_biglietto INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_lingua INTEGER NOT NULL DEFAULT 0,  -- int(11)
    descrizione TEXT NOT NULL DEFAULT '',  -- varchar(100)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    nome TEXT,  -- varchar(50)
    created_at TEXT  -- timestamp
);

CREATE TABLE clienti (
    id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    ragione_sociale TEXT,  -- varchar(128)
    partita_iva TEXT,  -- varchar(15)
    nome TEXT,  -- varchar(128)
    cognome TEXT,  -- varchar(128)
    email TEXT,  -- varchar(128)
    codice_fiscale TEXT,  -- varchar(21)
    indirizzo TEXT,  -- varchar(128)
    cap TEXT,  -- varchar(10)
    citta TEXT,  -- varchar(128)
    provincia TEXT,  -- varchar(2)
    stato TEXT,  -- varchar(64)
    telefono_1 TEXT,  -- varchar(20)
    telefono_2 TEXT,  -- varchar(20)
    flag_chiuso INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    id_tipologia_pagamento INTEGER,  -- int(11)
    id_tipologia_fatturazione INTEGER,  -- int(11)
    id_tipologia_cliente INTEGER,  -- int(11)
    id_cliente_gruppo INTEGER,  -- int(10) unsigned
    id_listino INTEGER,  -- int(11) unsigned
    commissioni REAL,  -- double(8,2)
    id_banca INTEGER,  -- int(10) unsigned
    id_iva INTEGER,  -- int(10) unsigned
    cup TEXT,  -- varchar(20)
    cig TEXT,  -- varchar(20)
    conto TEXT,  -- varchar(50)
    split_payment INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    codice_contabilita TEXT,  -- varchar(10)
    fido REAL NOT NULL DEFAULT 0,  -- decimal(12,2)
    avviso TEXT,  -- text
    privacy TEXT,  -- text
    partner_in INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    partner_out INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    pec TEXT,  -- varchar(100)
    ii_id_paese TEXT,  -- varchar(2)
    ii_id_codice TEXT,  -- varchar(28)
    ii_pec TEXT,  -- varchar(100)
    ii_ragione_sociale TEXT,  -- varchar(80)
    ii_codice_fiscale TEXT,  -- varchar(16)
    ii_flag_terzo INTEGER,  -- tinyint(1)
    regime_fiscale_privati TEXT,  -- varchar(4)
    regime_fiscale_pa TEXT,  -- varchar(4)
    interscambio_username TEXT,  -- varchar(50)
    interscambio_password TEXT,  -- varchar(50)
    created_at TEXT,  -- timestamp
    id_nazione TEXT,  -- varchar(191)
    saldo REAL NOT NULL DEFAULT 0  -- decimal(12,2)
);

CREATE TABLE corse (
    id_corsa INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_corsa_periodica INTEGER,  -- int(11)
    id_listino INTEGER NOT NULL DEFAULT 0,  -- int(11)
    partenza_data TEXT NOT NULL DEFAULT '',  -- date
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    blocca_overbooking INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    flag_bypassa INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    note TEXT,  -- text
    flag_chiuso INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    id_configurazione INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_tratta INTEGER NOT NULL DEFAULT 0,  -- int(11)
    diretta INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    partenza_ora TEXT NOT NULL DEFAULT '',  -- time
    time_ritardo INTEGER NOT NULL DEFAULT 0,  -- int(11)
    flag_sospeso INTEGER NOT NULL DEFAULT 0  -- tinyint(1)
);

CREATE TABLE ive (
    id_iva INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    codice TEXT NOT NULL DEFAULT '',  -- varchar(10)
    percentuale INTEGER NOT NULL DEFAULT 0,  -- int(11)
    descrizione TEXT NOT NULL DEFAULT '',  -- varchar(100)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    commissionabile INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    rimborsabile INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    id_detraibilita INTEGER NOT NULL DEFAULT 0,  -- tinyint(1) unsigned
    id_natura INTEGER,  -- int(11)
    created_at TEXT  -- timestamp
);

CREATE TABLE listini_codici (
    id_listino INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_stagione INTEGER NOT NULL DEFAULT 0,  -- int(11)
    codice TEXT NOT NULL DEFAULT '',  -- varchar(10)
    colore TEXT NOT NULL DEFAULT '',  -- varchar(6)
    note TEXT,  -- varchar(1000)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    listino_agenzia INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    created_at TEXT  -- timestamp
);

CREATE TABLE listini_dettaglio (
    id_dettaglio INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_listino INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_biglietto INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_log INTEGER,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    id_tariffa INTEGER NOT NULL DEFAULT 0,  -- int(11)
    created_at TEXT  -- timestamp
);

CREATE TABLE listini_dettaglio_log (
    id_log INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_dettaglio INTEGER,  -- int(11)
    prezzo REAL NOT NULL DEFAULT 0,  -- double(8,2)
    prezzo_ar REAL NOT NULL DEFAULT 0,  -- double(8,2)
    prezzo_prevendita REAL NOT NULL DEFAULT 0,  -- double(8,2)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    created_at TEXT  -- timestamp
);

CREATE TABLE movimenti_biglietti (
    id_movimento INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_turno INTEGER,  -- int(11)
    data TEXT NOT NULL DEFAULT '',  -- datetime
    id_cliente INTEGER,  -- int(11)
    note TEXT,  -- varchar(191)
    id_movimento_precedente INTEGER,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    id_prenotazione INTEGER,  -- int(11)
    created_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_abbonamento INTEGER,  -- int(11)
    codice_abbonamento TEXT,  -- varchar(20)
    id_vettore_andata INTEGER,  -- int(11)
    id_vettore_ritorno INTEGER,  -- int(11)
    voucher TEXT,  -- varchar(20)
    stato INTEGER NOT NULL DEFAULT 0,  -- tinyint(4)
    numero TEXT,  -- varchar(22)
    id_movimento_master INTEGER,  -- int(11)
    created_at TEXT,  -- timestamp
    flag_ristampa INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    checkin INTEGER NOT NULL DEFAULT 0  -- tinyint(1)
);

CREATE TABLE movimenti_biglietti_dettagli (
    id_dettaglio INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_movimento INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_corsa INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_log INTEGER,  -- int(11)
    id_iva INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_tipo_tessera INTEGER,  -- int(11)
    id_tessera INTEGER,  -- int(11)
    quantita REAL NOT NULL DEFAULT 0,  -- double
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    flag_ar TEXT NOT NULL DEFAULT '',  -- char(1)
    id_riga INTEGER,  -- int(20) unsigned
    prezzo REAL,  -- double(8,2)
    id_targa INTEGER,  -- int(11)
    prezzo_prevendita REAL NOT NULL DEFAULT 0,  -- double(8,2)
    id_child_riga INTEGER,  -- int(10) unsigned
    numero TEXT,  -- varchar(20)
    id_causale INTEGER,  -- int(11)
    id_gruppo INTEGER NOT NULL DEFAULT 0,  -- int(10) unsigned
    id_passeggero INTEGER,  -- int(10) unsigned
    id_riga_master INTEGER,  -- int(10) unsigned
    created_at TEXT,  -- timestamp
    flag_ristampa INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    checkin INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    id_dettaglio_slave INTEGER,  -- int(11)
    flag_collegabile INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    id_dettaglio_prenotazione INTEGER,  -- int(11)
    id_iva_prev INTEGER,  -- int(11)
    biglietto_custom TEXT  -- varchar(191)
);

CREATE TABLE movimenti_biglietti_pagamenti (
    id_pagamento INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_movimento INTEGER NOT NULL DEFAULT 0,  -- int(11)
    data TEXT NOT NULL DEFAULT '',  -- datetime
    prezzo REAL NOT NULL DEFAULT 0,  -- double(8,2)
    prezzo_prevendita REAL NOT NULL DEFAULT 0,  -- double(8,2)
    id_cliente INTEGER,  -- int(11)
    id_modalita INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    risposta TEXT,  -- text
    nome TEXT,  -- varchar(128)
    cognome TEXT,  -- varchar(128)
    email TEXT,  -- varchar(128)
    stato INTEGER NOT NULL DEFAULT 0,  -- tinyint(3) unsigned
    deleted_at TEXT,  -- timestamp
    created_at TEXT,  -- timestamp
    paymentId TEXT,  -- varchar(20)
    shopId TEXT,  -- varchar(30)
    bankId TEXT,  -- varchar(30)
    importo_rimborsato REAL NOT NULL DEFAULT 0  -- double(8,2)
);

CREATE TABLE navi (
    id_nave INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    codice TEXT NOT NULL DEFAULT '',  -- varchar(50)
    descrizione TEXT,  -- varchar(100)
    id_tipologia_nave INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    created_at TEXT  -- timestamp
);

CREATE TABLE navi_configurazioni (
    id_configurazione INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_nave INTEGER NOT NULL DEFAULT 0,  -- int(11)
    nome TEXT NOT NULL DEFAULT '',  -- varchar(100)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    created_at TEXT  -- timestamp
);

CREATE TABLE navi_configurazioni_sezioni (
    id_ncs INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_configurazione INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_sezione INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    id_gruppo INTEGER,  -- int(11)
    capacita INTEGER NOT NULL DEFAULT 0,  -- int(11)
    congelato INTEGER,  -- int(11)
    created_at TEXT  -- timestamp
);

CREATE TABLE navi_configurazioni_sezioni_biglietti (
    id_ncsb INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_ncs INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_biglietto INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    priorita INTEGER NOT NULL DEFAULT 0,  -- tinyint(4)
    created_at TEXT  -- timestamp
);

CREATE TABLE navi_sezioni (
    id_sezione INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    nome TEXT NOT NULL DEFAULT '',  -- varchar(100)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    created_at TEXT  -- timestamp
);

CREATE TABLE pagamenti_modalita (
    id_modalita INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    nome TEXT NOT NULL DEFAULT '',  -- varchar(50)
    tipologia TEXT NOT NULL DEFAULT '',  -- varchar(1)
    icona TEXT,  -- varchar(50)
    id_modalita_interscambio TEXT,  -- varchar(4)
    abilitato INTEGER NOT NULL DEFAULT 0  -- tinyint(1)
);

CREATE TABLE passeggeri_tipologie (
    id_tipologia_passeggero INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_macro_tipologia_passeggero INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    created_at TEXT  -- timestamp
);

CREATE TABLE passeggeri_tipologie_testi (
    id_tipologia_passeggero INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_lingua INTEGER NOT NULL DEFAULT 0,  -- int(11)
    nome TEXT NOT NULL DEFAULT '',  -- varchar(100)
    um TEXT NOT NULL DEFAULT '',  -- varchar(50)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    created_at TEXT  -- timestamp
);

CREATE TABLE porti (
    id_porto INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    codice TEXT NOT NULL DEFAULT '',  -- varchar(10)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    created_at TEXT  -- timestamp
);

CREATE TABLE porti_testi (
    id_porto INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_lingua INTEGER NOT NULL DEFAULT 0,  -- int(11)
    nome TEXT NOT NULL DEFAULT '',  -- varchar(191)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    created_at TEXT  -- timestamp
);

CREATE TABLE prenotazioni (
    id_prenotazione INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_cliente_sito INTEGER NOT NULL DEFAULT 0,  -- int(11)
    data TEXT NOT NULL DEFAULT '',  -- datetime
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    password TEXT NOT NULL DEFAULT '',  -- varchar(60)
    created_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_movimento INTEGER,  -- int(11)
    id_turno INTEGER,  -- int(11)
    stato INTEGER NOT NULL DEFAULT 0,  -- tinyint(4)
    id_vettore_andata INTEGER,  -- int(11)
    id_vettore_ritorno INTEGER,  -- int(11)
    numero TEXT,  -- varchar(22)
    id_anno INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_prenotazione_master INTEGER,  -- int(11)
    voucher TEXT,  -- varchar(20)
    id_cliente INTEGER,  -- int(11)
    deleted_at TEXT,  -- varchar(45)
    created_at TEXT,  -- timestamp
    id_abbonamento INTEGER,  -- int(11)
    codice_abbonamento TEXT  -- varchar(20)
);

CREATE TABLE prenotazioni_dettaglio (
    id_dettaglio INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_prenotazione INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_corsa INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_log INTEGER,  -- int(11)
    quantita INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    flag_ar TEXT NOT NULL DEFAULT '',  -- char(1)
    id_riga INTEGER,  -- int(10) unsigned
    prezzo REAL,  -- double(8,2)
    id_targa INTEGER,  -- int(11)
    id_iva INTEGER NOT NULL DEFAULT 0,  -- int(11)
    prezzo_prevendita REAL NOT NULL DEFAULT 0,  -- double(8,2)
    id_child_riga INTEGER,  -- int(10) unsigned
    numero TEXT,  -- varchar(20)
    id_causale INTEGER,  -- int(11)
    id_gruppo INTEGER NOT NULL DEFAULT 0,  -- int(10) unsigned
    id_passeggero INTEGER,  -- int(10) unsigned
    id_riga_master INTEGER,  -- int(10) unsigned
    created_at TEXT,  -- timestamp
    id_dettaglio_slave INTEGER,  -- int(11)
    rimborsato INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    flag_collegabile INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    id_iva_prev INTEGER,  -- int(11)
    id_dettaglio_movimento INTEGER,  -- int(11)
    biglietto_custom TEXT  -- varchar(191)
);

CREATE TABLE prenotazioni_pagamenti (
    id_transazione TEXT PRIMARY KEY,  -- varchar(50)
    risposta TEXT,  -- text
    nome TEXT,  -- varchar(128)
    cognome TEXT,  -- varchar(128)
    email TEXT,  -- varchar(128)
    stato INTEGER,  -- smallint(5) unsigned
    data_transazione TEXT NOT NULL DEFAULT '',  -- datetime
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    id_prenotazione INTEGER NOT NULL DEFAULT 0,  -- int(11)
    prezzo REAL,  -- double(8,2)
    id_modalita INTEGER,  -- int(10) unsigned
    id_cliente INTEGER,  -- int(10) unsigned
    created_at TEXT,  -- timestamp
    prezzo_prevendita REAL NOT NULL DEFAULT 0,  -- double(8,2)
    paymentId TEXT,  -- varchar(20)
    shopId TEXT,  -- varchar(30)
    bankId TEXT,  -- varchar(30)
    importo_rimborsato REAL NOT NULL DEFAULT 0  -- double(30,2)
);

CREATE TABLE stagioni (
    id_stagione INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    ordine INTEGER NOT NULL DEFAULT 0,  -- int(11)
    colore TEXT NOT NULL DEFAULT ''  -- varchar(6)
);

CREATE TABLE targhe (
    id_targa INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    targa TEXT NOT NULL DEFAULT '',  -- varchar(20)
    modello TEXT,  -- varchar(50)
    id_biglietto INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    lunghezza_effettiva REAL,  -- float
    id_tariffa INTEGER NOT NULL DEFAULT 0,  -- int(10) unsigned
    id_cliente INTEGER,  -- int(10) unsigned
    registrato INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    deleted_at TEXT  -- timestamp
);

CREATE TABLE tariffe (
    id_tariffa INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    codice TEXT NOT NULL DEFAULT '',  -- varchar(10)
    nome TEXT NOT NULL DEFAULT '',  -- varchar(50)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    flag_ar_obbligatorio INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    ordine INTEGER NOT NULL DEFAULT 0,  -- int(11)
    colore TEXT NOT NULL DEFAULT '',  -- varchar(6)
    created_at TEXT  -- timestamp
);

CREATE TABLE tratte (
    id_tratta INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    codice TEXT,  -- varchar(10)
    flag_attivo INTEGER,  -- tinyint(1)
    id_porto_partenza INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_porto_arrivo INTEGER NOT NULL DEFAULT 0,  -- int(11)
    ordine INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    deleted_at TEXT,  -- timestamp
    flag_abilita_overbooking INTEGER NOT NULL DEFAULT 0,  -- tinyint(1)
    raggio TEXT NOT NULL DEFAULT '',  -- varchar(1)
    id_vettore INTEGER NOT NULL DEFAULT 0,  -- int(10) unsigned
    tipologia TEXT NOT NULL DEFAULT '',  -- varchar(1)
    created_at TEXT,  -- timestamp
    id_tratta_gruppo INTEGER,  -- int(11)
    time_corsa_imbarco INTEGER NOT NULL DEFAULT 0,  -- int(11)
    time_corsa_partenza INTEGER NOT NULL DEFAULT 0  -- int(11)
);

CREATE TABLE tratte_navi (
    id_tratta_nave INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_tratta INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_nave INTEGER NOT NULL DEFAULT 0,  -- int(11)
    tempo_percorrenza INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    created_at TEXT  -- timestamp
);

CREATE TABLE tratte_testi (
    id_tratta INTEGER NOT NULL DEFAULT 0,  -- int(11)
    id_lingua INTEGER NOT NULL DEFAULT 0,  -- int(11)
    descrizione TEXT NOT NULL DEFAULT '',  -- varchar(100)
    updated_by INTEGER NOT NULL DEFAULT 0,  -- int(11)
    updated_at TEXT,  -- timestamp
    created_at TEXT  -- timestamp
);

CREATE TABLE biglietti_tratte_ive (
    id INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_biglietto INTEGER NOT NULL,  -- int(11)
    id_tratta INTEGER NOT NULL,  -- int(11)
    id_iva INTEGER NOT NULL,  -- int(11)
    created_at TEXT,  -- timestamp
    updated_at TEXT  -- timestamp
);
CREATE UNIQUE INDEX biglietti_tratte_ive_biglietto_tratta ON biglietti_tratte_ive (id_biglietto, id_tratta);

CREATE TABLE tratte_parametri_annullamento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,  -- int(10) unsigned
    id_tratta INTEGER NOT NULL,  -- int(11)
    a INTEGER NOT NULL,  -- ore minime alla partenza da cui vale la percentuale
    percentuale REAL NOT NULL,  -- penale in percentuale sul prezzo della riga annullata
    created_at TEXT,  -- timestamp
    updated_at TEXT  -- timestamp
);
