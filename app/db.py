"""Stockage local : un fichier SQLite dans le dossier de données."""

from __future__ import annotations

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from app.categories import PAR_DEFAUT

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY,
    magasin TEXT NOT NULL DEFAULT '',
    date TEXT,
    montant_cents INTEGER NOT NULL DEFAULT 0,
    categorie TEXT NOT NULL DEFAULT 'Autre',
    especes INTEGER NOT NULL DEFAULT 0,
    debite INTEGER NOT NULL DEFAULT 0,         -- pour un crédit : « Crédité »
    credit INTEGER NOT NULL DEFAULT 0,         -- remboursement saisi à la main (de l'argent qui rentre)
    photo TEXT,
    statut TEXT NOT NULL DEFAULT 'ok',      -- lecture | a_verifier | ok
    note TEXT,                              -- message de lecture (erreur Gemini, clé absente…)
    cree_le TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE TABLE IF NOT EXISTS soldes (
    id INTEGER PRIMARY KEY,
    montant_cents INTEGER NOT NULL,
    solde_reel_cents INTEGER,               -- figé quand le pointage suivant est saisi
    saisi_le TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE TABLE IF NOT EXISTS categories (     -- rubriques, dans l'ordre de création (rowid)
    nom TEXT PRIMARY KEY COLLATE NOCASE,
    couleur TEXT NOT NULL
);
"""


class Db:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.preparer()

    def preparer(self) -> None:
        """Tables manquantes et rubriques de départ (base neuve ou sauvegarde d'avant les rubriques)."""
        with self.tx() as c:
            c.executescript(SCHEMA)
            if "credit" not in {r[1] for r in c.execute("PRAGMA table_info(tickets)")}:  # base d'avant les crédits
                c.execute("ALTER TABLE tickets ADD COLUMN credit INTEGER NOT NULL DEFAULT 0")
            if not c.execute("SELECT 1 FROM categories LIMIT 1").fetchone():
                c.executemany("INSERT INTO categories (nom, couleur) VALUES (?, ?)", PAR_DEFAUT)

    @contextmanager
    def tx(self):
        """Une connexion par opération : simple et sûr entre les fils du serveur."""
        with closing(sqlite3.connect(self.path)) as c:
            c.row_factory = sqlite3.Row
            with c:
                yield c
