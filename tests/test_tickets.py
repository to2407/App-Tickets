def ids(tickets):
    return [t["id"] for t in tickets]


def test_a_pointer_liste_seulement_les_tickets_non_debites_plus_recents_d_abord(client, ticket):
    ancien = ticket(1000, date="2026-11-02")
    debite = ticket(2000, date="2026-11-20")
    recent = ticket(3000, date="2026-12-01")
    client.patch(f"/api/tickets/{debite['id']}", json={"debite": True})

    r = client.get("/api/tickets", params={"debite": False}).json()

    assert ids(r) == [recent["id"], ancien["id"]]


def test_historique_cherche_par_magasin_sans_tenir_compte_des_majuscules(client, ticket):
    lidl = ticket(1000, magasin="LIDL Rennes")
    ticket(2000, magasin="Carrefour")

    r = client.get("/api/tickets", params={"q": "lidl"}).json()

    assert ids(r) == [lidl["id"]]


def test_historique_filtre_par_periode_et_categorie(client, ticket):
    ticket(1000, date="2026-10-31", categorie="Maison")
    bon = ticket(2000, date="2026-11-15", categorie="Maison")
    ticket(3000, date="2026-11-16", categorie="Alimentation")
    ticket(4000, date="2026-12-01", categorie="Maison")

    r = client.get("/api/tickets", params={"du": "2026-11-01", "au": "2026-11-30", "categorie": "Maison"}).json()

    assert ids(r) == [bon["id"]]


def test_categorie_inconnue_refusee(client):
    r = client.post("/api/tickets", json={"montant_cents": 100, "categorie": "Bidule"})

    assert r.status_code == 422


def test_supprimer_un_ticket(client, ticket):
    t = ticket(1000)

    assert client.delete(f"/api/tickets/{t['id']}").status_code == 200
    assert client.get("/api/tickets").json() == []
    assert client.delete(f"/api/tickets/{t['id']}").status_code == 404
