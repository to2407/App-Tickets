"""Sauvegarde ZIP (base + photos) et restauration. La clé Gemini n'est pas sauvegardée."""

from __future__ import annotations

import datetime as dt
import re
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path
from typing import BinaryIO

NOM_PHOTO = re.compile(r"^photos/[0-9a-f]{32}\.(jpe?g|png|webp|heic|heif)$")


class SauvegardeInvalide(ValueError):
    pass


def creer(db_path: Path, photos: Path, destination: Path) -> None:
    """Écrit la sauvegarde dans un fichier, sans la charger en mémoire (les photos pèsent vite des Go)."""
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as z:
        copie = Path(tmp) / "tickets.sqlite"
        # API de sauvegarde de SQLite : copie cohérente même si l'application écrit en même temps.
        with closing(sqlite3.connect(db_path)) as src, closing(sqlite3.connect(copie)) as dst:
            src.backup(dst)
        z.write(copie, "tickets.sqlite")
        for f in sorted(photos.iterdir()):
            z.write(f, f"photos/{f.name}", compress_type=zipfile.ZIP_STORED)  # déjà compressées


def restaurer(fichier: BinaryIO, db_path: Path, photos: Path, dossier_copies: Path) -> None:
    """Remplace base et photos par celles de la sauvegarde ; l'état actuel est d'abord copié."""
    try:
        z = zipfile.ZipFile(fichier)
        noms = z.namelist()
    except zipfile.BadZipFile as e:
        raise SauvegardeInvalide("Ce fichier n'est pas une sauvegarde (ZIP illisible).") from e
    if "tickets.sqlite" not in noms or any(n != "tickets.sqlite" and not NOM_PHOTO.match(n) for n in noms):
        raise SauvegardeInvalide("Ce fichier n'est pas une sauvegarde de Tickets de courses.")
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "tickets.sqlite"
        with z.open("tickets.sqlite") as src, base.open("wb") as dst:
            shutil.copyfileobj(src, dst)
        try:
            with closing(sqlite3.connect(base)) as c:
                c.execute("SELECT id FROM tickets LIMIT 1")
                c.execute("SELECT id FROM soldes LIMIT 1")
        except sqlite3.DatabaseError as e:
            raise SauvegardeInvalide("La base de cette sauvegarde est abîmée.") from e

        dossier_copies.mkdir(parents=True, exist_ok=True)
        horodatage = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
        creer(db_path, photos, dossier_copies / f"avant-restauration-{horodatage}.zip")

        with closing(sqlite3.connect(base)) as src, closing(sqlite3.connect(db_path)) as dst:
            src.backup(dst)
    for f in photos.iterdir():
        f.unlink()
    for n in noms:
        if n != "tickets.sqlite":
            with z.open(n) as src, (photos / n.removeprefix("photos/")).open("wb") as dst:
                shutil.copyfileobj(src, dst)
