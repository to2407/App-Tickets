"""Erreurs renvoyées par l'API Gemini : la réponse HTTP est simulée (frontière du système)."""

import io
import json
import urllib.error

import pytest

from app import gemini


def refus(monkeypatch, code, corps):
    def urlopen(req, timeout):
        raise urllib.error.HTTPError(req.full_url, code, "erreur", {}, io.BytesIO(json.dumps(corps).encode()))
    monkeypatch.setattr(gemini.urllib.request, "urlopen", urlopen)


def appeler():
    with pytest.raises(RuntimeError) as e:
        gemini.appeler("cle", "modele", b"photo", "image/jpeg", ["Alimentation", "Autre"])
    return str(e.value)


def test_cle_invalide_dit_de_verifier_la_cle(monkeypatch):
    refus(monkeypatch, 400, {"error": {"code": 400, "message": "API key not valid. Please pass a valid API key.",
                                       "status": "INVALID_ARGUMENT",
                                       "details": [{"reason": "API_KEY_INVALID"}]}})
    assert "Clé Gemini refusée" in appeler()


def test_photo_refusee_ne_met_pas_la_cle_en_cause(monkeypatch):
    refus(monkeypatch, 400, {"error": {"code": 400, "message": "Unable to process input image.",
                                       "status": "INVALID_ARGUMENT"}})
    message = appeler()
    assert "Clé" not in message
    assert "photo" in message


def test_gemini_injoignable_donne_la_cause_technique(monkeypatch):
    def urlopen(req, timeout):
        raise urllib.error.URLError("[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed")
    monkeypatch.setattr(gemini.urllib.request, "urlopen", urlopen)

    message = appeler()

    assert "connexion internet" in message and "CERTIFICATE_VERIFY_FAILED" in message


def test_reponse_trop_lente_ne_parle_pas_de_connexion(monkeypatch):
    def urlopen(req, timeout):
        raise TimeoutError("The read operation timed out")
    monkeypatch.setattr(gemini.urllib.request, "urlopen", urlopen)

    message = appeler()

    assert "trop de temps" in message and "connexion" not in message


def test_gemini_surcharge_propose_de_relire(monkeypatch):
    refus(monkeypatch, 503, {"error": {"code": 503, "message": "This model is currently experiencing high demand.",
                                       "status": "UNAVAILABLE"}})
    assert "surchargé" in appeler()
