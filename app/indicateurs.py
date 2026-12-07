"""Indicateurs de dépenses, nettes des remboursements (crédits). Un ticket sans date compte à sa date d'ajout."""

from __future__ import annotations

JOUR = "COALESCE(date, date(cree_le))"
MONTANT = "(CASE WHEN credit THEN -montant_cents ELSE montant_cents END)"  # un remboursement retranche
DEPENSE = "NOT (credit AND auto)"  # un crédit automatique (salaire…) est un revenu, pas un remboursement


def mois_decale(mois: str, n: int) -> str:
    annee, m = map(int, mois.split("-"))
    i = annee * 12 + (m - 1) + n
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def reste_a_debiter(c) -> int:
    return c.execute("SELECT COALESCE(SUM(montant_cents), 0) FROM tickets "
                     "WHERE NOT debite AND NOT especes AND NOT credit").fetchone()[0]


def a_recevoir(c) -> int:
    """Remboursements pas encore arrivés sur le compte (« Crédité » pas coché)."""
    return c.execute("SELECT COALESCE(SUM(montant_cents), 0) FROM tickets "
                     "WHERE NOT debite AND NOT especes AND credit").fetchone()[0]


def en_attente(c) -> int:
    """Ce que le solde de la banque ne montre pas encore : solde réel = banque - en_attente."""
    return reste_a_debiter(c) - a_recevoir(c)


def mouvements_depuis_solde(c) -> int:
    """Ce que les tickets cochés depuis le dernier solde saisi ont dû changer à la banque (débit < 0, crédit > 0)."""
    return c.execute("SELECT COALESCE(SUM(CASE WHEN credit THEN montant_cents ELSE -montant_cents END), 0) FROM tickets "
                     "WHERE debite AND NOT especes AND debite_pendant = (SELECT MAX(id) FROM soldes)").fetchone()[0]


def calculer(c, mois: str) -> dict:
    def total(m: str) -> tuple[int, int]:
        return tuple(c.execute(f"SELECT COALESCE(SUM({MONTANT}), 0), COUNT(*) - COALESCE(SUM(credit), 0) FROM tickets "  # noqa: S608
                               f"WHERE {DEPENSE} AND substr({JOUR}, 1, 7) = ?", (m,)).fetchone())

    total_cents, nombre = total(mois)
    debut = mois_decale(mois, -11)
    par_mois = dict(c.execute(f"SELECT substr({JOUR}, 1, 7) AS m, SUM({MONTANT}) FROM tickets "  # noqa: S608
                              f"WHERE {DEPENSE} AND m BETWEEN ? AND ? GROUP BY m", (debut, mois)).fetchall())
    categories = c.execute(f"SELECT categorie, SUM({MONTANT}) AS t FROM tickets "  # noqa: S608
                           f"WHERE {DEPENSE} AND substr({JOUR}, 1, 7) = ? GROUP BY categorie HAVING t > 0 ORDER BY t DESC", (mois,)).fetchall()  # que des remboursements : pas de barre
    magasins = c.execute(f"SELECT MIN(trim(magasin)), SUM({MONTANT}) AS t, COUNT(*) - SUM(credit) FROM tickets "  # noqa: S608
                         f"WHERE {DEPENSE} AND substr({JOUR}, 1, 7) = ? AND trim(magasin) != '' "
                         "GROUP BY lower(trim(magasin)) HAVING t > 0 ORDER BY t DESC LIMIT 5", (mois,)).fetchall()
    soldes = c.execute("SELECT montant_cents, saisi_le, solde_reel_cents FROM soldes ORDER BY id").fetchall()
    attente = en_attente(c)
    return {
        "mois": mois,
        "total_cents": total_cents,
        "total_mois_precedent_cents": total(mois_decale(mois, -1))[0],
        "nombre_tickets": nombre,
        "panier_moyen_cents": round(total_cents / nombre) if nombre else 0,
        "par_categorie": [{"nom": n, "total_cents": t} for n, t in categories],
        "top_magasins": [{"nom": n, "total_cents": t, "nombre": k} for n, t, k in magasins],
        "evolution": [{"mois": m, "total_cents": par_mois.get(m, 0)}
                      for m in (mois_decale(debut, i) for i in range(12))],
        "soldes": [{"saisi_le": s["saisi_le"], "solde_banque_cents": s["montant_cents"],
                    # Le dernier pointage est calculé en direct ; les précédents sont figés.
                    "solde_reel_cents": s["montant_cents"] - attente if i == len(soldes) - 1 else s["solde_reel_cents"]}
                   for i, s in enumerate(soldes)],
    }
