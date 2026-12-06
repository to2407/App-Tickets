"""File de lecture des photos : un seul fil, une photo à la fois (quota gratuit de Gemini)."""

from __future__ import annotations

import queue
import threading
from pathlib import Path

from app import gemini
from app.categories import AUTRE

MIMES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
         ".heic": "image/heic", ".heif": "image/heif"}


class Lecture:
    def __init__(self, db, photos: Path, reglages, appeler) -> None:
        self.db, self.photos, self.reglages, self.appeler = db, photos, reglages, appeler
        self.file: queue.Queue[int] = queue.Queue()
        threading.Thread(target=self._boucle, daemon=True, name="lecture-tickets").start()
        self.reprendre()

    def ajouter(self, ticket_id: int) -> None:
        with self.db.tx() as c:
            c.execute("UPDATE tickets SET statut = 'lecture', note = NULL WHERE id = ?", (ticket_id,))
        self.file.put(ticket_id)

    def reprendre(self) -> None:
        """Relance les lectures interrompues (application fermée en pleine lecture, ou sauvegarde faite à ce moment)."""
        with self.db.tx() as c:
            ids = [r[0] for r in c.execute("SELECT id FROM tickets WHERE statut = 'lecture'")]
        for ticket_id in ids:
            self.file.put(ticket_id)

    def attendre(self) -> None:
        self.file.join()

    def _boucle(self) -> None:
        while True:
            ticket_id = self.file.get()
            try:
                self._lire(ticket_id)
            except Exception as e:  # noqa: BLE001 - le ticket reste à remplir à la main
                self._noter(ticket_id, str(e) or "Lecture impossible.")
            finally:
                self.file.task_done()

    def _lire(self, ticket_id: int) -> None:
        with self.db.tx() as c:
            row = c.execute("SELECT photo FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        if row is None or not row["photo"]:
            return  # supprimé entre-temps
        r = self.reglages()
        if not r.get("gemini_cle"):
            return self._noter(ticket_id, "Pas de clé Gemini (Réglages) : à remplir à la main.")
        with self.db.tx() as c:
            categories = [r[0] for r in c.execute("SELECT nom FROM categories")]
        chemin = self.photos / row["photo"]
        reponse = self.appeler(r["gemini_cle"], r.get("gemini_modele") or gemini.MODELE_PAR_DEFAUT,
                               chemin.read_bytes(), MIMES[chemin.suffix.lower()], categories)
        champs = gemini.interpreter(reponse, categories)
        with self.db.tx() as c:
            # Rubrique supprimée pendant la lecture : « Autre ».
            c.execute("UPDATE tickets SET magasin = ?, date = ?, montant_cents = ?, "
                      "categorie = COALESCE((SELECT nom FROM categories WHERE nom = ?), ?), especes = ?, "
                      "statut = 'a_verifier', note = NULL WHERE id = ?",
                      (champs["magasin"], champs["date"], champs["montant_cents"], champs["categorie"], AUTRE,
                       champs["especes"], ticket_id))

    def _noter(self, ticket_id: int, note: str) -> None:
        with self.db.tx() as c:
            c.execute("UPDATE tickets SET statut = 'a_verifier', note = ? WHERE id = ?", (note, ticket_id))
