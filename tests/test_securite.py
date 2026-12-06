"""L'API locale ne doit répondre qu'à l'interface de l'application, pas à un site web ouvert à côté."""

PHOTO = b"\xff\xd8\xff\xe0"


def test_requete_qui_modifie_sans_l_en_tete_de_l_application_refusee(client):
    r = client.post("/api/tickets/photos", files=[("photos", ("a.jpg", PHOTO, "image/jpeg"))],
                    headers={"X-Tickets": ""})

    assert r.status_code == 403
    assert client.get("/api/tickets").json() == []


def test_nom_d_hote_etranger_refuse(client):
    # Rebinding DNS : un site se fait passer pour 127.0.0.1 sous son propre nom.
    assert client.get("/api/tickets", headers={"Host": "attaquant.example:8765"}).status_code == 400
