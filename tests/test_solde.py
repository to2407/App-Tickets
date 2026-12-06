def test_solde_reel_retire_les_tickets_pas_encore_debites(client, ticket):
    # Exemple du cadrage : la banque affiche 500 €, 300 € de tickets pas encore débités.
    client.post("/api/soldes", json={"montant_cents": 50000})
    ticket(30000)
    deja = ticket(20000)
    client.patch(f"/api/tickets/{deja['id']}", json={"debite": True})

    r = client.get("/api/resume").json()

    assert r["solde_banque_cents"] == 50000
    assert r["reste_a_debiter_cents"] == 30000
    assert r["solde_reel_cents"] == 20000


def test_ticket_paye_en_especes_ne_reste_pas_a_debiter(client, ticket):
    client.post("/api/soldes", json={"montant_cents": 10000})
    ticket(2500, especes=True)
    ticket(1000)

    r = client.get("/api/resume").json()

    assert r["reste_a_debiter_cents"] == 1000
    assert r["solde_reel_cents"] == 9000


def test_sans_solde_saisi_le_solde_reel_est_inconnu(client, ticket):
    ticket(1000)

    r = client.get("/api/resume").json()

    assert r["solde_banque_cents"] is None
    assert r["solde_reel_cents"] is None
    assert r["reste_a_debiter_cents"] == 1000


def test_le_dernier_solde_saisi_fait_foi(client):
    client.post("/api/soldes", json={"montant_cents": 50000})
    client.post("/api/soldes", json={"montant_cents": 42000})

    assert client.get("/api/resume").json()["solde_banque_cents"] == 42000
