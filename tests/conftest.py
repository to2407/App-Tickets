import pytest
from fastapi.testclient import TestClient

from app.api import create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path), base_url="http://127.0.0.1", headers={"X-Tickets": "1"}) as c:
        yield c


@pytest.fixture
def ticket(client):
    """Crée un ticket saisi à la main ; renvoie son contenu."""
    def make(montant_cents, **champs):
        data = {"magasin": "Leclerc", "date": "2026-12-01", "categorie": "Alimentation", **champs,
                "montant_cents": montant_cents}
        r = client.post("/api/tickets", json=data)
        assert r.status_code == 200, r.text
        return r.json()
    return make
