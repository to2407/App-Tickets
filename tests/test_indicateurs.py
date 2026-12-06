def test_indicateurs_du_mois(client, ticket):
    ticket(10000, date="2026-11-10", magasin="Lidl")
    ticket(3000, date="2026-12-01", magasin="Lidl", categorie="Alimentation")
    ticket(5000, date="2026-12-03", magasin="Leroy Merlin", categorie="Maison")
    ticket(1000, date="2026-12-05", magasin="Lidl", categorie="Alimentation", especes=True)

    r = client.get("/api/indicateurs", params={"mois": "2026-12"}).json()

    assert r["total_cents"] == 9000                 # les espèces sont aussi des dépenses
    assert r["total_mois_precedent_cents"] == 10000
    assert r["nombre_tickets"] == 3
    assert r["panier_moyen_cents"] == 3000
    assert r["par_categorie"] == [{"nom": "Maison", "total_cents": 5000},
                                  {"nom": "Alimentation", "total_cents": 4000}]
    assert r["top_magasins"] == [{"nom": "Leroy Merlin", "total_cents": 5000, "nombre": 1},
                                 {"nom": "Lidl", "total_cents": 4000, "nombre": 2}]


def test_evolution_sur_douze_mois_avec_les_mois_vides(client, ticket):
    ticket(1000, date="2026-01-15")
    ticket(2000, date="2026-12-01")
    ticket(9999, date="2025-12-31")                 # hors des 12 mois

    evolution = client.get("/api/indicateurs", params={"mois": "2026-12"}).json()["evolution"]

    assert [m["mois"] for m in evolution] == [f"2026-{m:02d}" for m in range(1, 13)]
    assert evolution[0]["total_cents"] == 1000
    assert evolution[5]["total_cents"] == 0
    assert evolution[11]["total_cents"] == 2000


def test_mois_sans_ticket(client):
    r = client.get("/api/indicateurs", params={"mois": "2026-12"}).json()

    assert r["total_cents"] == 0
    assert r["panier_moyen_cents"] == 0


def test_evolution_du_solde_reel_garde_chaque_pointage(client, ticket):
    # Pointage 1 : la banque affiche 500 €, 300 € pas encore débités → 200 €.
    client.post("/api/soldes", json={"montant_cents": 50000})
    t = ticket(30000)
    # Pointage 2 : la banque affiche 200 € ; le ticket est ensuite coché débité.
    client.post("/api/soldes", json={"montant_cents": 20000})
    client.patch(f"/api/tickets/{t['id']}", json={"debite": True})

    soldes = client.get("/api/indicateurs", params={"mois": "2026-12"}).json()["soldes"]

    assert [(s["solde_banque_cents"], s["solde_reel_cents"]) for s in soldes] == [(50000, 20000), (20000, 20000)]
