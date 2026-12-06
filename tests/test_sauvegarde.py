import io
import zipfile

PHOTO = b"\xff\xd8\xff\xe0 photo du ticket"


def etat(client):
    return client.get("/api/tickets").json(), client.get("/api/resume").json()


def test_restaurer_une_sauvegarde_redonne_tickets_soldes_et_photos(client, ticket):
    client.post("/api/soldes", json={"montant_cents": 50000})
    ticket(1234, magasin="Lidl")
    envoi = client.post("/api/tickets/photos", files=[("photos", ("t.jpg", PHOTO, "image/jpeg"))]).json()
    client.app.state.lecture.attendre()
    avant = etat(client)
    zip_ = client.get("/api/sauvegarde")
    assert zip_.status_code == 200

    ticket(9999, magasin="Ajouté après")
    client.delete(f"/api/tickets/{envoi[0]['id']}")
    client.post("/api/soldes", json={"montant_cents": 1})
    r = client.post("/api/restauration", files={"fichier": ("sauvegarde.zip", zip_.content, "application/zip")})

    assert r.status_code == 200, r.text
    assert etat(client) == avant
    assert client.get(avant[0][0]["photo_url"]).content == PHOTO


def test_fichier_qui_n_est_pas_une_sauvegarde_refuse_sans_rien_toucher(client, ticket):
    ticket(1234)
    avant = etat(client)
    faux = io.BytesIO()
    with zipfile.ZipFile(faux, "w") as z:
        z.writestr("../../evil.txt", "x")

    for contenu in (b"pas un zip", faux.getvalue()):
        r = client.post("/api/restauration", files={"fichier": ("x.zip", contenu, "application/zip")})
        assert r.status_code == 400

    assert etat(client) == avant


def test_la_restauration_garde_une_copie_de_l_etat_precedent(client, ticket, tmp_path):
    zip_vide = client.get("/api/sauvegarde").content
    ticket(1234)

    client.post("/api/restauration", files={"fichier": ("s.zip", zip_vide, "application/zip")})

    copies = list((tmp_path / "sauvegardes").glob("avant-restauration-*.zip"))
    assert len(copies) == 1
    assert client.get("/api/tickets").json() == []
