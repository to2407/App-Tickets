"""Rubriques modifiables dans Réglages : ajout, renommage, couleur, suppression."""


def noms(client):
    return [c["nom"] for c in client.get("/api/categories").json()]


def test_rubriques_de_depart_avec_autre_en_dernier(client):
    r = client.get("/api/categories").json()

    assert [c["nom"] for c in r] == ["Alimentation", "Maison", "Hygiène & santé", "Carburant & transport",
                                     "Vêtements", "Loisirs", "Autre"]
    assert r[0]["couleur"] == "#4f9e5e"
    assert r[0]["nb_tickets"] == 0


def test_ajouter_une_rubrique_utilisable_par_les_tickets_et_placee_avant_autre(client, ticket):
    r = client.post("/api/categories", json={"nom": "  Animaux  "})

    assert r.status_code == 200, r.text
    assert noms(client)[-2:] == ["Animaux", "Autre"]
    assert ticket(500, categorie="Animaux")["categorie"] == "Animaux"


def test_nouvelle_rubrique_recoit_une_couleur_libre(client):
    client.post("/api/categories", json={"nom": "Animaux"})

    animaux = client.get("/api/categories").json()[-2]

    assert animaux["couleur"] == "#a8765a"  # première couleur que n'utilise aucune rubrique de départ


def test_rubrique_en_double_ou_vide_refusee(client):
    assert client.post("/api/categories", json={"nom": "maison"}).status_code == 409
    assert client.post("/api/categories", json={"nom": "   "}).status_code == 422
    assert client.post("/api/categories", json={"nom": "Animaux", "couleur": "red; x"}).status_code == 422
    assert "maison" not in noms(client)


def test_renommer_une_rubrique_renomme_ses_tickets(client, ticket):
    t = ticket(500, categorie="Maison")

    r = client.put("/api/categories/Maison", json={"nom": "Maison & bricolage", "couleur": "#5f6fb0"})

    assert r.status_code == 200, r.text
    assert noms(client)[1] == "Maison & bricolage"  # garde sa place
    assert client.get(f"/api/tickets/{t['id']}").json()["categorie"] == "Maison & bricolage"
    assert client.get("/api/categories").json()[1]["couleur"] == "#5f6fb0"


def test_renommer_vers_une_rubrique_existante_refuse(client):
    assert client.put("/api/categories/Maison", json={"nom": "loisirs"}).status_code == 409
    assert client.put("/api/categories/Bidule", json={"nom": "Truc"}).status_code == 404


def test_supprimer_une_rubrique_range_ses_tickets_dans_autre(client, ticket):
    t = ticket(500, categorie="Loisirs")
    assert client.get("/api/categories").json()[5]["nb_tickets"] == 1

    r = client.delete("/api/categories/Loisirs")

    assert r.status_code == 200, r.text
    assert "Loisirs" not in noms(client)
    assert client.get(f"/api/tickets/{t['id']}").json()["categorie"] == "Autre"


def test_autre_ne_se_supprime_ni_ne_se_renomme_mais_change_de_couleur(client):
    assert client.delete("/api/categories/Autre").status_code == 400
    assert client.put("/api/categories/Autre", json={"nom": "Divers"}).status_code == 400
    assert client.put("/api/categories/Autre", json={"nom": "Autre", "couleur": "#a8765a"}).status_code == 200
    assert noms(client)[-1] == "Autre"


def test_ticket_range_sous_le_nom_exact_de_la_rubrique(client, ticket):
    t = ticket(500, categorie="maison")
    client.put("/api/categories/Maison", json={"nom": "Logement"})

    assert client.get(f"/api/tickets/{t['id']}").json()["categorie"] == "Logement"


def test_sauvegarde_d_avant_les_rubriques_redonne_les_rubriques_de_depart(client, ticket, tmp_path):
    import io
    import sqlite3
    import zipfile
    from contextlib import closing

    ancienne = tmp_path / "ancienne.sqlite"  # base de la version 0.1.x : pas de table des rubriques
    with closing(sqlite3.connect(ancienne)) as c, c:
        c.executescript("CREATE TABLE tickets (id INTEGER PRIMARY KEY, magasin TEXT NOT NULL DEFAULT '', date TEXT,"
                        " montant_cents INTEGER NOT NULL DEFAULT 0, categorie TEXT NOT NULL DEFAULT 'Autre',"
                        " especes INTEGER NOT NULL DEFAULT 0, debite INTEGER NOT NULL DEFAULT 0, photo TEXT,"
                        " statut TEXT NOT NULL DEFAULT 'ok', note TEXT, cree_le TEXT NOT NULL DEFAULT '');"
                        "CREATE TABLE soldes (id INTEGER PRIMARY KEY, montant_cents INTEGER NOT NULL,"
                        " solde_reel_cents INTEGER, saisi_le TEXT NOT NULL DEFAULT '');"
                        "INSERT INTO tickets (magasin, categorie) VALUES ('Lidl', 'Maison');")
    zip_ = io.BytesIO()
    with zipfile.ZipFile(zip_, "w") as z:
        z.write(ancienne, "tickets.sqlite")
    client.post("/api/categories", json={"nom": "Animaux"})

    r = client.post("/api/restauration", files={"fichier": ("s.zip", zip_.getvalue(), "application/zip")})

    assert r.status_code == 200, r.text
    assert "Animaux" not in noms(client) and "Maison" in noms(client)
    assert client.get("/api/categories").json()[1]["nb_tickets"] == 1
    t = client.get("/api/tickets").json()[0]
    assert t["credit"] is False and t["auto"] is False and t["debite_pendant"] is None  # colonnes ajoutées aux bases plus anciennes
    assert client.get("/api/resume").json()["mouvements_depuis_solde_cents"] == 0


def test_rubrique_avec_une_barre_oblique_se_renomme_et_se_supprime(client):
    client.post("/api/categories", json={"nom": "Bricolage / jardin"})

    assert client.put("/api/categories/Bricolage%20%2F%20jardin", json={"nom": "Jardin / déco"}).status_code == 200
    assert client.delete("/api/categories/Jardin%20%2F%20d%C3%A9co").status_code == 200
    assert "Jardin / déco" not in noms(client)
