"""Indicateurs de dépenses. Un ticket sans date compte à sa date d'ajout."""

from __future__ import annotations

JOUR = "COALESCE(date, date(cree_le))"


def mois_decale(mois: str, n: int) -> str:
    annee, m = map(int, mois.split("-"))
    i = annee * 12 + (m - 1) + n
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def reste_a_debiter(c) -> int:
    return c.execute("SELECT COALESCE(SUM(montant_cents), 0) FROM tickets WHERE NOT debite AND NOT especes").fetchone()[0]


def calculer(c, mois: str) -> dict:
    def total(m: str) -> tuple[int, int]:
        return tuple(c.execute(f"SELECT COALESCE(SUM(montant_cents), 0), COUNT(*) FROM tickets "  # noqa: S608
                               f"WHERE substr({JOUR}, 1, 7) = ?", (m,)).fetchone())

    total_cents, nombre = total(mois)
    debut = mois_decale(mois, -11)
    par_mois = dict(c.execute(f"SELECT substr({JOUR}, 1, 7) AS m, SUM(montant_cents) FROM tickets "  # noqa: S608
                              "WHERE m BETWEEN ? AND ? GROUP BY m", (debut, mois)).fetchall())
    categories = c.execute(f"SELECT categorie, SUM(montant_cents) AS t FROM tickets "  # noqa: S608
                           f"WHERE substr({JOUR}, 1, 7) = ? GROUP BY categorie ORDER BY t DESC", (mois,)).fetchall()
    magasins = c.execute(f"SELECT MIN(trim(magasin)), SUM(montant_cents) AS t, COUNT(*) FROM tickets "  # noqa: S608
                         f"WHERE substr({JOUR}, 1, 7) = ? AND trim(magasin) != '' "
                         "GROUP BY lower(trim(magasin)) ORDER BY t DESC LIMIT 5", (mois,)).fetchall()
    soldes = c.execute("SELECT montant_cents, saisi_le, solde_reel_cents FROM soldes ORDER BY id").fetchall()
    reste = reste_a_debiter(c)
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
                    "solde_reel_cents": s["montant_cents"] - reste if i == len(soldes) - 1 else s["solde_reel_cents"]}
                   for i, s in enumerate(soldes)],
    }
