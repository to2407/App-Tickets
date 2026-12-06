"""Mise à jour à la demande : les Releases GitHub sont simulées (frontière du système)."""

import importlib
import platform
import urllib.error

import pytest

from app import mise_a_jour

DEPOT = mise_a_jour.DEPOT
DMG = mise_a_jour.FICHIER_MAC


def release(tag, fichiers=(DMG,)):
    return {
        "tag_name": tag,
        "body": "Notes",
        "html_url": f"https://github.com/{DEPOT}/releases/tag/{tag}",
        "assets": [{"name": n, "size": 1234, "digest": "sha256:" + "ab" * 32,
                    "browser_download_url": f"https://github.com/{DEPOT}/releases/download/{tag}/{n}"} for n in fichiers],
    }


def test_nouvelle_version_proposee_avec_son_fichier_mac():
    info = mise_a_jour.verifier("0.1.0", lire=lambda url: release("v0.2.0"))
    assert info["disponible"] is True and info["derniere"] == "0.2.0" and info["actuelle"] == "0.1.0"
    assert info["fichier"]["url"].endswith("/v0.2.0/" + DMG)


def test_versions_comparees_comme_des_nombres():
    assert mise_a_jour.verifier("0.9.0", lire=lambda url: release("v0.10.0"))["disponible"] is True
    assert mise_a_jour.verifier("0.2.0", lire=lambda url: release("v0.2.0"))["disponible"] is False
    assert mise_a_jour.verifier("0.3.0", lire=lambda url: release("v0.2.0"))["disponible"] is False


def test_sans_internet_message_clair():
    def hors_ligne(url):
        raise urllib.error.URLError("no route")

    with pytest.raises(mise_a_jour.ErreurMiseAJour, match="connexion internet"):
        mise_a_jour.verifier("0.1.0", lire=hors_ligne)


def test_aucune_version_publiee():
    def absente(url):
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    with pytest.raises(mise_a_jour.ErreurMiseAJour, match="Aucune version"):
        mise_a_jour.verifier("0.1.0", lire=absente)


def test_fichier_venant_d_un_autre_site_refuse():
    r = release("v1.0.0")
    r["assets"][0]["browser_download_url"] = "https://exemple.com/" + DMG
    info = mise_a_jour.verifier("0.1.0", lire=lambda url: r)
    assert info["disponible"] is True and info["fichier"] is None  # téléchargement à la main seulement


def test_installation_seulement_depuis_l_application_installee():
    info = mise_a_jour.verifier("0.1.0", lire=lambda url: release("v0.2.0"))
    with pytest.raises(mise_a_jour.ErreurMiseAJour, match="application installée"):
        mise_a_jour.installer(info["fichier"], installee=False)


def test_fichier_telecharge_doit_correspondre_a_l_empreinte_publiee(tmp_path):
    info = mise_a_jour.verifier("0.1.0", lire=lambda url: release("v0.2.0"))
    with pytest.raises(mise_a_jour.ErreurMiseAJour, match="abîmé"):
        mise_a_jour.telecharger(info["fichier"], tmp_path, ouvrir=lambda url: [b"x" * 1234])
    assert list(tmp_path.iterdir()) == []


def test_script_de_remplacement_echange_les_applications_et_relance(tmp_path):
    app = tmp_path / "Applications" / "Tickets de courses.app"
    script = mise_a_jour.script_mac(app.with_name(app.name + ".nouvelle"), app, 1234, tmp_path / "maj.log")
    assert f"'{app}'" in script and "kill -0 1234" in script     # chemins avec espaces protégés ; attend la fermeture
    assert "ancienne" in script and f"open '{app}'" in script   # ancienne version remise en cas d'échec, puis relance
    assert "TicketsCourses" not in script                       # les données ne sont jamais touchées


def test_l_api_donne_la_version_installee_et_la_derniere(client, monkeypatch):
    from app import __version__
    monkeypatch.setattr(mise_a_jour, "lire_json", lambda url: release("v99.0.0"))

    info = client.get("/api/mise-a-jour").json()

    assert info["actuelle"] == __version__ and info["derniere"] == "99.0.0"
    assert info["disponible"] is True and info["automatique"] is False  # lancée depuis le code, pas installée


def test_la_sauvegarde_est_faite_avant_l_installation(client, ticket, tmp_path, monkeypatch):
    monkeypatch.setattr(mise_a_jour, "lire_json", lambda url: release("v99.0.0"))
    ticket(1234)

    r = client.post("/api/mise-a-jour/installer", json={"sauvegarder": True})

    assert r.status_code == 400 and "application installée" in r.json()["detail"]  # tests : pas d'application installée
    assert len(list((tmp_path / "sauvegardes").glob("avant-mise-a-jour-*.zip"))) == 1


@pytest.mark.parametrize(("machine", "attendu"), [("x86_64", "Tickets-de-courses-macOS-Intel.dmg"),
                                                   ("arm64", "Tickets-de-courses-macOS.dmg")])
def test_mac_intel_recoit_la_version_intel(monkeypatch, machine, attendu):
    monkeypatch.setattr(platform, "machine", lambda: machine)
    try:
        module = importlib.reload(mise_a_jour)
        rel = release("v0.2.0", fichiers=("Tickets-de-courses-macOS.dmg", "Tickets-de-courses-macOS-Intel.dmg"))
        assert module.verifier("0.1.0", lire=lambda url: rel)["fichier"]["nom"] == attendu
    finally:
        monkeypatch.undo()
        importlib.reload(mise_a_jour)
