"""Envoi des photos depuis le téléphone, sur le même Wi-Fi, sans cloud.

Un second petit serveur, lancé seulement quand la personne affiche le QR code, écoute sur le
réseau local. Il n'a que deux routes (la page et l'envoi), protégées par un jeton tiré à
chaque lancement de l'application : l'API principale reste sur 127.0.0.1.
"""

from __future__ import annotations

import contextlib
import secrets
import socket
import threading
import time
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse

PAGE = (Path(__file__).parent / "telephone.html").read_text("utf-8")


def create_telephone_app(enregistrer_photos) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.jeton = secrets.token_urlsafe(16)

    def verifier(jeton: str) -> None:
        if not secrets.compare_digest(jeton.encode(), app.state.jeton.encode()):
            raise HTTPException(403, "Lien expiré : scannez à nouveau le QR code affiché sur l'ordinateur.")

    @app.get("/", response_class=HTMLResponse)
    def page(jeton: str = ""):
        verifier(jeton)
        return PAGE

    @app.post("/photos")
    def recevoir(jeton: str = "", photos: list[UploadFile] = File()):
        verifier(jeton)
        return {"recues": len(enregistrer_photos(photos))}

    return app


def ip_locale() -> str | None:
    """Adresse de l'ordinateur sur le Wi-Fi (aucun paquet n'est envoyé)."""
    with contextlib.closing(socket.socket(socket.AF_INET, socket.SOCK_DGRAM)) as s:
        try:
            s.connect(("192.168.0.1", 9))
            ip = s.getsockname()[0]
        except OSError:
            return None
    return None if ip.startswith("127.") else ip


class ServeurTelephone:
    """Démarré à la première demande du QR code, arrêté avec l'application (fil démon)."""

    def __init__(self, app: FastAPI) -> None:
        self.app = app
        self.url: str | None = None
        self._verrou = threading.Lock()

    def demarrer(self) -> str | None:
        with self._verrou:
            if self.url:
                return self.url
            ip = ip_locale()
            if ip is None:
                return None
            import uvicorn

            with contextlib.closing(socket.socket()) as s:
                s.bind(("0.0.0.0", 0))  # noqa: S104 - le téléphone doit joindre l'ordinateur
                port = s.getsockname()[1]
            serveur = uvicorn.Server(uvicorn.Config(self.app, host="0.0.0.0", port=port,  # noqa: S104
                                                    log_level="warning", access_log=False, log_config=None))
            threading.Thread(target=serveur.run, daemon=True, name="serveur-telephone").start()
            for _ in range(200):
                if serveur.started:
                    self.url = f"http://{ip}:{port}/?jeton={self.app.state.jeton}"
                    break
                time.sleep(0.05)
            return self.url
