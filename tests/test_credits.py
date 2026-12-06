"""Crédits saisis à la main (remboursements) : ils s'ajoutent au solde réel tant qu'ils ne sont pas crédités."""


def test_credit_en_attente_s_ajoute_au_solde_reel_jusqu_a_etre_credite(client, ticket):
    # Banque 500 €, 300 € de tickets pas encore débités, remboursement de 30 € pas encore arrivé.
    client.post("/api/soldes", json={"montant_cents": 50000})
    ticket(30000)
    rembourse = ticket(3000, magasin="Decathlon", categorie="Loisirs", credit=True)
    assert rembourse["credit"] is True

    r = client.get("/api/resume").json()
    assert (r["reste_a_debiter_cents"], r["a_recevoir_cents"], r["solde_reel_cents"]) == (30000, 3000, 23000)

    client.patch(f"/api/tickets/{rembourse['id']}", json={"debite": True})  # « Crédité » : arrivé sur le compte
    r = client.get("/api/resume").json()
    assert (r["a_recevoir_cents"], r["solde_reel_cents"]) == (0, 20000)


def test_nouveau_pointage_fige_le_solde_reel_credits_compris(client, ticket):
    client.post("/api/soldes", json={"montant_cents": 50000})
    ticket(3000, credit=True)
    client.post("/api/soldes", json={"montant_cents": 60000})

    soldes = client.get("/api/indicateurs", params={"mois": "2026-12"}).json()["soldes"]

    assert soldes[0]["solde_reel_cents"] == 53000


def test_les_indicateurs_comptent_les_depenses_nettes_des_remboursements(client, ticket):
    ticket(5000, date="2026-12-03", magasin="Zara", categorie="Vêtements")
    ticket(2000, date="2026-12-08", magasin="Zara", categorie="Vêtements", credit=True)
    ticket(1000, date="2026-12-09", magasin="Lidl", categorie="Alimentation")

    r = client.get("/api/indicateurs", params={"mois": "2026-12"}).json()

    assert r["total_cents"] == 4000
    assert r["nombre_tickets"] == 2                 # un remboursement n'est pas un achat
    assert r["par_categorie"] == [{"nom": "Vêtements", "total_cents": 3000},
                                  {"nom": "Alimentation", "total_cents": 1000}]
    assert r["top_magasins"][0] == {"nom": "Zara", "total_cents": 3000, "nombre": 1}
    assert r["evolution"][-1]["total_cents"] == 4000


def test_un_magasin_qui_n_a_fait_que_rembourser_n_est_pas_dans_le_top(client, ticket):
    ticket(1000, date="2026-12-03", magasin="Lidl")
    ticket(2000, date="2026-12-04", magasin="Fnac", credit=True)

    r = client.get("/api/indicateurs", params={"mois": "2026-12"}).json()

    assert [m["nom"] for m in r["top_magasins"]] == ["Lidl"]
