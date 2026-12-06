"""Lecture des photos par Gemini : la réponse HTTP de Gemini est simulée (frontière du système)."""

import json

import pytest
from fastapi.testclient import TestClient

from app.api import create_app

PHOTO = b"\xff\xd8\xff\xe0 faux jpeg"


def reponse_gemini(texte: str) -> dict:
    """Corps de réponse de generateContent, tel que renvoyé par l'API Gemini."""
    return {"candidates": [{"content": {"role": "model", "parts": [{"text": texte}]}}]}


class FauxGemini:
    def __init__(self, *reponses):
        self.reponses = list(reponses)
        self.appels = []

    def __call__(self, cle, modele, image, mime, categories):
        self.appels.append({"cle": cle, "modele": modele, "image": image, "mime": mime, "categories": categories})
        r = self.reponses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


@pytest.fixture
def avec_gemini(tmp_path):
    ouverts = []

    def make(*reponses, cle="cle-test"):
        faux = FauxGemini(*reponses)
        client = TestClient(create_app(tmp_path, appeler_gemini=faux), base_url="http://127.0.0.1", headers={"X-Tickets": "1"})
        ouverts.append(client.__enter__())
        if cle:
            client.put("/api/reglages", json={"gemini_cle": cle})
        return client, faux
    yield make
    for c in ouverts:
        c.__exit__(None, None, None)


def envoyer(client, nom="ticket.jpg", contenu=PHOTO):
    r = client.post("/api/tickets/photos", files=[("photos", (nom, contenu, "image/jpeg"))])
    assert r.status_code == 200, r.text
    client.app.state.lecture.attendre()
    return client.get(f"/api/tickets/{r.json()[0]['id']}").json()


def test_photo_lue_par_gemini_remplit_le_ticket(avec_gemini):
    client, faux = avec_gemini(reponse_gemini(json.dumps(
        {"magasin": "Carrefour Market", "date": "2026-12-04", "montant": 47.35,
         "categorie": "Alimentation", "especes": False})))

    t = envoyer(client)

    assert t["magasin"] == "Carrefour Market"
    assert t["date"] == "2026-12-04"
    assert t["montant_cents"] == 4735
    assert t["categorie"] == "Alimentation"
    assert t["especes"] is False
    assert t["statut"] == "a_verifier"
    assert faux.appels[0]["cle"] == "cle-test"
    assert faux.appels[0]["image"] == PHOTO
    assert faux.appels[0]["mime"] == "image/jpeg"
    assert client.get(t["photo_url"]).content == PHOTO


def test_reponse_approximative_de_gemini_reste_utilisable(avec_gemini):
    client, _ = avec_gemini(reponse_gemini(
        '```json\n{"magasin": "Lidl", "date": "04/12/2026", "montant": "12,90", "categorie": "Courses", "especes": true}\n```'))

    t = envoyer(client)

    assert t["magasin"] == "Lidl"
    assert t["date"] is None              # date illisible : à corriger à la main
    assert t["montant_cents"] == 1290
    assert t["categorie"] == "Autre"      # catégorie hors liste
    assert t["especes"] is True


def test_sans_cle_gemini_le_ticket_est_a_remplir_a_la_main(avec_gemini):
    client, faux = avec_gemini(cle=None)

    t = envoyer(client)

    assert faux.appels == []
    assert t["statut"] == "a_verifier"
    assert "clé" in t["note"]


def test_echec_de_gemini_laisse_le_ticket_a_remplir_et_relisible(avec_gemini):
    client, _ = avec_gemini(RuntimeError("Quota Gemini épuisé"),
                            reponse_gemini('{"magasin": "Aldi", "montant": 5, "categorie": "Maison"}'))

    t = envoyer(client)
    assert t["statut"] == "a_verifier"
    assert "Quota" in t["note"]

    client.post(f"/api/tickets/{t['id']}/relire")
    client.app.state.lecture.attendre()
    t = client.get(f"/api/tickets/{t['id']}").json()
    assert t["magasin"] == "Aldi"
    assert t["note"] is None


def test_fichier_qui_n_est_pas_une_image_refuse(avec_gemini):
    client, _ = avec_gemini()

    r = client.post("/api/tickets/photos", files=[("photos", ("virus.exe", b"MZ", "application/octet-stream"))])

    assert r.status_code == 400


def test_supprimer_le_ticket_supprime_sa_photo(avec_gemini, tmp_path):
    client, _ = avec_gemini(cle=None)
    t = envoyer(client)

    client.delete(f"/api/tickets/{t['id']}")

    assert list((tmp_path / "photos").iterdir()) == []


def ticket_en_lecture_interrompue(dossier):
    """État laissé par une application fermée pendant la lecture : un ticket resté « lecture »."""
    from app.db import Db
    (dossier / "photos").mkdir(parents=True, exist_ok=True)
    (dossier / "photos" / f"{'a' * 32}.jpg").write_bytes(PHOTO)
    with Db(dossier / "tickets.sqlite").tx() as c:
        return c.execute("INSERT INTO tickets (photo, statut) VALUES (?, 'lecture')", (f"{'a' * 32}.jpg",)).lastrowid


def test_lecture_interrompue_reprend_au_lancement(avec_gemini, tmp_path):
    ticket_id = ticket_en_lecture_interrompue(tmp_path)

    client, _ = avec_gemini(cle=None)
    client.app.state.lecture.attendre()

    assert client.get(f"/api/tickets/{ticket_id}").json()["statut"] == "a_verifier"


def test_lecture_interrompue_reprend_apres_restauration(avec_gemini, tmp_path):
    from app import sauvegarde
    autre = tmp_path / "autre-mac"
    ticket_id = ticket_en_lecture_interrompue(autre)
    sauvegarde.creer(autre / "tickets.sqlite", autre / "photos", autre / "s.zip")
    client, _ = avec_gemini(cle=None)

    client.post("/api/restauration", files={"fichier": ("s.zip", (autre / "s.zip").read_bytes(), "application/zip")})
    client.app.state.lecture.attendre()

    assert client.get(f"/api/tickets/{ticket_id}").json()["statut"] == "a_verifier"


def test_gemini_classe_dans_les_rubriques_de_la_personne(avec_gemini):
    client, faux = avec_gemini(reponse_gemini('{"magasin": "Animalis", "montant": 20, "categorie": "Animaux"}'))
    client.post("/api/categories", json={"nom": "Animaux"})
    client.delete("/api/categories/Loisirs")

    t = envoyer(client)

    assert "Animaux" in faux.appels[0]["categories"] and "Loisirs" not in faux.appels[0]["categories"]
    assert t["categorie"] == "Animaux"


def test_rubrique_supprimee_pendant_la_lecture_donne_autre(avec_gemini):
    client, faux = avec_gemini(reponse_gemini('{"magasin": "Fnac", "montant": 30, "categorie": "Loisirs"}'))

    def lire_puis_supprimer(*args):  # la personne supprime « Loisirs » pendant que Gemini lit la photo
        client.delete("/api/categories/Loisirs")
        return faux(*args)

    client.app.state.lecture.appeler = lire_puis_supprimer
    t = envoyer(client)

    assert t["categorie"] == "Autre"


def test_ancien_modele_lent_remplace_par_le_modele_rapide(avec_gemini):
    client, faux = avec_gemini(reponse_gemini('{"magasin": "Grand Frais", "montant": 10.16, "categorie": "Alimentation"}'))
    client.put("/api/reglages", json={"gemini_modele": "gemini-flash-latest"})  # enregistré par les versions 0.1.x

    envoyer(client)

    assert faux.appels[0]["modele"] == "gemini-flash-lite-latest"
    assert client.get("/api/reglages").json()["gemini_modele"] == "gemini-flash-lite-latest"
