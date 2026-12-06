"""Mise à jour à la demande (lien « Rechercher une mise à jour »), comme dans l'App Voix.

Seulement quand la personne clique : aucune vérification automatique. Les versions sont les Releases
du dépôt public ``DEPOT`` (le workflow y publie le .dmg à chaque nouveau numéro, app/__init__.py).
Les données (Documents/TicketsCourses) ne sont jamais touchées : seule l'application est remplacée,
puis relancée.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from pathlib import Path

DEPOT = "to2407/App-Tickets"
# Noms donnés par .github/workflows/build.yml : une version par type de processeur (Intel ou Apple Silicon).
FICHIER_MAC = "Tickets-de-courses-macOS-Intel.dmg" if platform.machine() == "x86_64" else "Tickets-de-courses-macOS.dmg"
DELAI_S = 15


class ErreurMiseAJour(RuntimeError):
    """Message affiché tel quel."""


def _version(texte: str) -> tuple[int, ...]:
    try:
        return tuple(int(x) for x in texte.strip().lstrip("vV").split("."))
    except ValueError as e:
        raise ErreurMiseAJour(f"Numéro de version illisible : {texte}") from e


def lire_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "TicketsCourses"})
    with urllib.request.urlopen(req, timeout=DELAI_S) as r:  # noqa: S310 (adresse https fixe)
        return json.load(r)


def verifier(actuelle: str, lire: Callable[[str], dict] = lire_json) -> dict:
    """Compare la version installée à la dernière publiée ; ``fichier`` = le .dmg à télécharger."""
    try:
        rel = lire(f"https://api.github.com/repos/{DEPOT}/releases/latest")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise ErreurMiseAJour("Aucune version n'est encore publiée.") from e
        raise ErreurMiseAJour(f"Le serveur des mises à jour ne répond pas correctement (erreur {e.code}).") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ErreurMiseAJour("Impossible de joindre le serveur des mises à jour : vérifiez la connexion internet. "
                              f"(Détail : {getattr(e, 'reason', e)})") from e
    derniere = rel.get("tag_name", "").lstrip("vV")
    prefixe = f"https://github.com/{DEPOT}/releases/download/".lower()  # GitHub ignore la casse
    asset = next((a for a in rel.get("assets", []) if a.get("name") == FICHIER_MAC), None)
    fichier = None
    if asset and str(asset.get("browser_download_url", "")).lower().startswith(prefixe):
        fichier = {"nom": asset["name"], "url": asset["browser_download_url"], "taille": asset.get("size"),
                   "empreinte": (asset.get("digest") or "").removeprefix("sha256:") or None}
    return {"actuelle": actuelle, "derniere": derniere, "disponible": _version(derniere) > _version(actuelle),
            "notes": rel.get("body") or "", "page": rel.get("html_url") or f"https://github.com/{DEPOT}/releases",
            "fichier": fichier}


def _morceaux(url: str) -> Iterable[bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": "TicketsCourses"})
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (adresse vérifiée par verifier)
        while morceau := r.read(1 << 20):
            yield morceau


def telecharger(fichier: dict, dossier: Path, ouvrir: Callable[[str], Iterable[bytes]] = _morceaux) -> Path:
    """Télécharge le fichier et vérifie sa taille et son empreinte (SHA-256) publiées."""
    sortie = Path(dossier) / fichier["nom"]
    empreinte = hashlib.sha256()
    try:
        with sortie.open("wb") as f:
            for morceau in ouvrir(fichier["url"]):
                f.write(morceau)
                empreinte.update(morceau)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        sortie.unlink(missing_ok=True)
        raise ErreurMiseAJour("Le téléchargement a été interrompu : vérifiez la connexion internet et réessayez.") from e
    taille_ok = not fichier.get("taille") or sortie.stat().st_size == fichier["taille"]
    if not taille_ok or (fichier.get("empreinte") and empreinte.hexdigest() != fichier["empreinte"]):
        sortie.unlink(missing_ok=True)
        raise ErreurMiseAJour("Le fichier téléchargé est abîmé ou incomplet : réessayez.")
    return sortie


def _preparer(dmg: Path, copie: Path) -> Path:
    """Copie la nouvelle application à côté de l'ancienne (même dossier : l'échange sera instantané)."""
    shutil.rmtree(copie, ignore_errors=True)
    montage = Path(tempfile.mkdtemp(prefix="tickets-dmg-"))
    try:
        subprocess.run(["hdiutil", "attach", "-nobrowse", "-readonly", "-quiet", "-mountpoint", str(montage), str(dmg)],  # noqa: S603, S607
                       check=True, timeout=120)
        try:
            subprocess.run(["ditto", str(next(montage.glob("*.app"))), str(copie)], check=True, timeout=600)  # noqa: S603, S607
        finally:
            subprocess.run(["hdiutil", "detach", "-quiet", str(montage)], check=False, timeout=60)  # noqa: S603, S607
    except (subprocess.SubprocessError, StopIteration, OSError) as e:
        shutil.rmtree(copie, ignore_errors=True)
        raise ErreurMiseAJour("Impossible de préparer la nouvelle version : réessayez.") from e
    return copie


def script_mac(nouvelle: Path, app: Path, pid: int, journal: Path) -> str:
    """Après la fermeture de l'application : échange des deux .app, ancienne remise en cas d'échec, relance."""
    q = shlex.quote
    ancienne = q(str(app) + ".ancienne")
    return f"""#!/bin/bash
exec >> {q(str(journal))} 2>&1
echo "--- mise à jour $(date)"
while kill -0 {pid} 2>/dev/null; do sleep 0.2; done
rm -rf {ancienne}
if mv {q(str(app))} {ancienne}; then
  if mv {q(str(nouvelle))} {q(str(app))}; then rm -rf {ancienne}; echo "remplacée"
  else mv {ancienne} {q(str(app))}; echo "échec : ancienne version remise"; fi
fi
rm -rf {q(str(nouvelle))}
open {q(str(app))}
"""


def installer(fichier: dict | None, installee: bool, journal_dir: Path | None = None) -> None:
    """Télécharge la nouvelle version et lance le remplacement, qui attend la fermeture de l'application."""
    if not installee:
        raise ErreurMiseAJour("La mise à jour automatique ne fonctionne que dans l'application installée.")
    if sys.platform != "darwin":
        raise ErreurMiseAJour("Mise à jour automatique disponible seulement sur Mac.")
    if not fichier:
        raise ErreurMiseAJour("Pas de fichier de mise à jour : téléchargez-le depuis la page des versions.")
    travail = Path(tempfile.mkdtemp(prefix="tickets-maj-"))
    dmg = telecharger(fichier, travail)
    journal = Path(journal_dir or travail) / "mise-a-jour.log"
    journal.parent.mkdir(parents=True, exist_ok=True)
    app = Path(sys.executable).resolve().parents[2]  # …/Tickets de courses.app/Contents/MacOS/TicketsCourses
    nouvelle = _preparer(dmg, app.with_name(app.name + ".nouvelle"))
    dmg.unlink(missing_ok=True)
    script = travail / "maj.sh"
    script.write_text(script_mac(nouvelle, app, os.getpid(), journal), encoding="utf-8")
    subprocess.Popen(["/bin/bash", str(script)], start_new_session=True, cwd=travail)  # noqa: S603


def fermer_application() -> None:
    """Ferme la fenêtre peu après la réponse : le script de remplacement attend cette fermeture."""
    time.sleep(1.5)  # laisse partir la réponse à l'interface
    try:
        import webview

        for fenetre in list(webview.windows):
            fenetre.destroy()
    except Exception:  # noqa: BLE001 - le filet ci-dessous ferme quand même
        pass
    time.sleep(8)
    os._exit(0)  # filet de sécurité si la fenêtre ne s'est pas fermée
