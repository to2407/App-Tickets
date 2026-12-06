"""Lignes automatiques : un débit ou un crédit ajouté tout seul chaque mois, le jour choisi."""
import datetime as dt

import pytest
from fastapi.testclient import TestClient

from app.api import create_app


@pytest.fixture
def jour():
    return {"aujourdhui": dt.date(2026, 12, 3)}


@pytest.fixture
def client(tmp_path, jour):
    app = create_app(tmp_path, aujourdhui=lambda: jour["aujourdhui"])
    with TestClient(app, base_url="http://127.0.0.1", headers={"X-Tickets": "1"}) as c:
        yield c


def salaire(client, **champs):
    r = client.post("/api/recurrentes", json={"nom": "Salaire", "montant_cents": 180000, "categorie": "Autre",
                                              "credit": True, "jour": 5, **champs})
    assert r.status_code == 200, r.text
    return r.json()


def tickets(client):
    return [(t["magasin"], t["date"], t["montant_cents"], t["credit"], t["auto"], t["debite"])
            for t in reversed(client.get("/api/tickets").json())]


def test_la_ligne_arrive_le_jour_choisi_non_cochee(client, jour):
    r = salaire(client)
    assert r["prochaine"] == "2026-12-05"
    assert tickets(client) == []  # le 3 : pas encore

    jour["aujourdhui"] = dt.date(2026, 12, 5)

    assert tickets(client) == [("Salaire", "2026-12-05", 180000, True, True, False)]
    assert client.get("/api/resume").json()["a_recevoir_cents"] == 180000  # « Reste à créditer »


def test_a_l_ouverture_les_mois_manques_sont_rattrapes_une_seule_fois(client, jour):
    salaire(client)
    jour["aujourdhui"] = dt.date(2027, 2, 8)

    client.get("/api/resume")
    client.get("/api/resume")

    assert [t[1] for t in tickets(client)] == ["2026-12-05", "2027-01-05", "2027-02-05"]
    assert client.get("/api/recurrentes").json()[0]["prochaine"] == "2027-03-05"


def test_jour_choisi_aujourd_hui_la_ligne_arrive_tout_de_suite(client):
    assert salaire(client, jour=3)["prochaine"] == "2027-01-03"
    assert [t[1] for t in tickets(client)] == ["2026-12-03"]


def test_jour_choisi_deja_passe_la_premiere_ligne_arrive_le_mois_suivant(client):
    assert salaire(client, jour=2)["prochaine"] == "2027-01-02"
    assert tickets(client) == []


def test_le_31_tombe_le_dernier_jour_des_mois_courts(client, jour):
    salaire(client, jour=31, credit=False, nom="Loyer", categorie="Maison")
    jour["aujourdhui"] = dt.date(2027, 3, 31)

    assert [t[1] for t in tickets(client)] == ["2026-12-31", "2027-01-31", "2027-02-28", "2027-03-31"]


def test_modifier_ne_change_que_les_mois_suivants(client, jour):
    r = salaire(client)
    jour["aujourdhui"] = dt.date(2026, 12, 10)
    client.get("/api/tickets")

    m = client.put(f"/api/recurrentes/{r['id']}", json={"nom": "Salaire", "montant_cents": 190000,
                                                        "categorie": "Autre", "credit": True, "jour": 20})

    assert m.status_code == 200, m.text
    assert m.json()["prochaine"] == "2027-01-20"  # pas une deuxième ligne en décembre
    assert tickets(client) == [("Salaire", "2026-12-05", 180000, True, True, False)]


def test_supprimer_garde_les_lignes_deja_creees(client, jour):
    r = salaire(client)
    jour["aujourdhui"] = dt.date(2027, 1, 6)
    client.get("/api/tickets")

    assert client.delete(f"/api/recurrentes/{r['id']}").status_code == 200
    jour["aujourdhui"] = dt.date(2027, 3, 6)

    assert len(tickets(client)) == 2
    assert client.get("/api/recurrentes").json() == []


def test_entrees_refusees(client):
    base = {"nom": "Loyer", "montant_cents": 60000, "categorie": "Maison", "credit": False, "jour": 5}
    assert client.post("/api/recurrentes", json={**base, "jour": 0}).status_code == 422
    assert client.post("/api/recurrentes", json={**base, "jour": 32}).status_code == 422
    assert client.post("/api/recurrentes", json={**base, "montant_cents": 0}).status_code == 422
    assert client.post("/api/recurrentes", json={**base, "nom": "  "}).status_code == 422
    assert client.post("/api/recurrentes", json={**base, "categorie": "Bidule"}).status_code == 422
    assert client.put("/api/recurrentes/99", json=base).status_code == 404


def test_la_rubrique_suit_les_renommages_et_suppressions(client):
    salaire(client, nom="Loyer", categorie="Maison", credit=False)
    client.put("/api/categories/Maison", json={"nom": "Logement"})
    assert client.get("/api/recurrentes").json()[0]["categorie"] == "Logement"

    client.delete("/api/categories/Logement")
    assert client.get("/api/recurrentes").json()[0]["categorie"] == "Autre"


def test_un_revenu_automatique_ne_compte_pas_dans_les_depenses(client, jour):
    salaire(client)
    salaire(client, nom="Loyer", categorie="Maison", credit=False, montant_cents=60000)
    jour["aujourdhui"] = dt.date(2026, 12, 6)
    client.post("/api/tickets", json={"magasin": "Decathlon", "date": "2026-12-06", "montant_cents": 2000,
                                      "categorie": "Loisirs", "credit": True})  # remboursement à la main

    r = client.get("/api/indicateurs", params={"mois": "2026-12"}).json()

    assert r["total_cents"] == 60000 - 2000  # le loyer compte, le remboursement retranche, le salaire non
    assert r["par_categorie"] == [{"nom": "Maison", "total_cents": 60000}]
    assert client.get("/api/resume").json()["a_recevoir_cents"] == 180000 + 2000


def test_a_venir_et_solde_prevu_en_fin_de_mois(client, jour):
    client.post("/api/soldes", json={"montant_cents": 250000})
    salaire(client, nom="Loyer RENNES", montant_cents=25000, jour=20)          # crédit à venir le 20
    salaire(client, nom="EDF", montant_cents=12500, credit=False, jour=28)     # débit à venir le 28
    salaire(client, nom="Salaire KJ", montant_cents=100000, jour=1)            # passé : en janvier
    jour["aujourdhui"] = dt.date(2026, 12, 6)

    r = client.get("/api/resume").json()

    assert [(l["nom"], l["prochaine"]) for l in r["a_venir"]] == [("Loyer RENNES", "2026-12-20"), ("EDF", "2026-12-28")]
    assert r["fin_mois"] == "2026-12-31"
    assert r["prevu_fin_mois_cents"] == 250000 + 25000 - 12500


def test_une_ligne_arrivee_quitte_a_venir_et_compte_deja_dans_le_solde_reel(client, jour):
    client.post("/api/soldes", json={"montant_cents": 250000})
    salaire(client, nom="EDF", montant_cents=12500, credit=False, jour=5)
    jour["aujourdhui"] = dt.date(2026, 12, 5)

    r = client.get("/api/resume").json()

    assert r["a_venir"] == []
    assert r["solde_reel_cents"] == r["prevu_fin_mois_cents"] == 250000 - 12500  # pas compté deux fois


def test_pas_de_solde_prevu_sans_solde_banque_ni_ligne_automatique(client):
    assert client.get("/api/resume").json()["prevu_fin_mois_cents"] is None
    client.post("/api/soldes", json={"montant_cents": 1000})
    assert client.get("/api/resume").json()["prevu_fin_mois_cents"] is None
