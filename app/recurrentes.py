"""Lignes automatiques : chaque mois, le jour choisi, une ligne (débit ou crédit) s'ajoute aux tickets."""

from __future__ import annotations

import calendar
import datetime as dt


def echeance(annee: int, mois: int, jour: int) -> dt.date:
    """Le ``jour`` du mois, ou son dernier jour s'il est plus court (le 31 → le 30 avril)."""
    return dt.date(annee, mois, min(jour, calendar.monthrange(annee, mois)[1]))


def mois_suivant(d: dt.date, jour: int) -> dt.date:
    return echeance(d.year + d.month // 12, d.month % 12 + 1, jour)


def a_partir_de(d: dt.date, jour: int, aujourdhui: dt.date) -> dt.date:
    """Échéance du mois de ``d``, ou du mois suivant si elle est déjà passée."""
    e = echeance(d.year, d.month, jour)
    return e if e >= aujourdhui else mois_suivant(e, jour)


def generer(c, aujourdhui: dt.date) -> None:
    """Ajoute les lignes arrivées à échéance, mois manqués compris (l'application n'est pas toujours ouverte)."""
    for r in c.execute("SELECT * FROM recurrentes WHERE prochaine <= ?", (aujourdhui.isoformat(),)).fetchall():
        d = dt.date.fromisoformat(r["prochaine"])
        while d <= aujourdhui:
            suivante = mois_suivant(d, r["jour"])
            # Avance d'abord l'échéance : si une autre requête l'a déjà fait, on n'ajoute rien (pas de doublon).
            if not c.execute("UPDATE recurrentes SET prochaine = ? WHERE id = ? AND prochaine = ?",
                             (suivante.isoformat(), r["id"], d.isoformat())).rowcount:
                break
            c.execute("INSERT INTO tickets (magasin, date, montant_cents, categorie, credit, auto) VALUES (?, ?, ?, ?, ?, 1)",
                      (r["nom"], d.isoformat(), r["montant_cents"], r["categorie"], r["credit"]))
            d = suivante
