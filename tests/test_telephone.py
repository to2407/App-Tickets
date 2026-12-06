"""Page d'envoi pour le téléphone : un petit serveur à part, sur le Wi-Fi, protégé par un jeton."""

import pytest
from fastapi.testclient import TestClient

PHOTO = b"\xff\xd8\xff\xe0 photo prise au telephone"


@pytest.fixture
def telephone(client):
    app_tel = client.app.state.telephone
    with TestClient(app_tel) as t:
        yield t, app_tel.state.jeton


def test_le_telephone_envoie_des_photos_qui_arrivent_dans_l_application(client, telephone):
    tel, jeton = telephone

    assert "Tickets" in tel.get("/", params={"jeton": jeton}).text
    r = tel.post("/photos", params={"jeton": jeton}, files=[("photos", ("IMG_1.jpg", PHOTO, "image/jpeg")),
                                                            ("photos", ("IMG_2.jpg", PHOTO, "image/jpeg"))])

    assert r.status_code == 200, r.text
    assert r.json() == {"recues": 2}
    client.app.state.lecture.attendre()
    assert len(client.get("/api/tickets").json()) == 2


def test_sans_le_bon_jeton_le_telephone_est_refuse(client, telephone):
    tel, _ = telephone

    assert tel.get("/", params={"jeton": "faux"}).status_code == 403
    r = tel.post("/photos", params={"jeton": "faux"}, files=[("photos", ("a.jpg", PHOTO, "image/jpeg"))])
    assert r.status_code == 403
    assert client.get("/api/tickets").json() == []


def test_le_serveur_du_telephone_n_expose_pas_l_api(client, telephone):
    tel, jeton = telephone

    assert tel.get("/api/tickets", params={"jeton": jeton}).status_code == 404
    assert tel.get("/api/sauvegarde", params={"jeton": jeton}).status_code == 404


def test_jeton_avec_accent_refuse_proprement(client, telephone):
    tel, _ = telephone

    assert tel.get("/", params={"jeton": "é"}).status_code == 403
