"""Point d'entrée de l'application de bureau.

Lance le serveur local sur 127.0.0.1 (port libre) puis ouvre la fenêtre (pywebview).

    python -m app.launcher               # fenêtre de l'application
    python -m app.launcher --navigateur  # dans le navigateur
    python -m app.launcher --verifier    # vérification sans fenêtre (build)
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import json
import os
import socket
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from app import paths

TITRE = "Tickets de courses"


def free_port() -> int:
    with contextlib.closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class LocalServer:
    def __init__(self, data_dir: Path, port: int | None = None) -> None:
        import uvicorn

        from app.api import create_app

        self.port = port or free_port()
        self.url = f"http://127.0.0.1:{self.port}/"
        self.app = create_app(data_dir, frontend=paths.FRONTEND_DIST)
        self.server = uvicorn.Server(uvicorn.Config(self.app, host="127.0.0.1", port=self.port,
                                                    log_level="warning", access_log=False, log_config=None))
        self.thread = threading.Thread(target=self.server.run, daemon=True, name="serveur-local")

    def start(self, timeout: float = 30.0) -> None:
        self.thread.start()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.server.started:
                return
            if not self.thread.is_alive():
                break
            time.sleep(0.05)
        raise RuntimeError("Le moteur de l'application n'a pas pu démarrer.")

    def stop(self) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=5)


def _log_to_file(data_dir: Path) -> None:
    """Application empaquetée : pas de console, le journal va dans TicketsCourses/journal/."""
    folder = data_dir / "journal"
    folder.mkdir(parents=True, exist_ok=True)
    sys.stdout = sys.stderr = open(folder / "application.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
    print(f"--- démarrage {time.strftime('%Y-%m-%d %H:%M:%S')}")


def verify() -> dict:
    report: dict = {"interface": paths.FRONTEND_DIST.is_dir(), "fenetre": importlib.util.find_spec("webview") is not None}
    with tempfile.TemporaryDirectory(prefix="tickets-verif-", ignore_cleanup_errors=True) as tmp:
        server = LocalServer(Path(tmp))
        server.start()
        try:
            with urllib.request.urlopen(server.url + "api/resume", timeout=10) as r:  # noqa: S310 (127.0.0.1)
                report["resume"] = json.loads(r.read().decode("utf-8"))
            with urllib.request.urlopen(server.url, timeout=10) as r:  # noqa: S310
                report["page"] = TITRE in r.read().decode("utf-8")
        finally:
            server.stop()
    if paths.FROZEN:  # Gemini et les mises à jour passent par HTTPS : les certificats doivent être trouvés
        import ssl

        report["trousseau"] = ssl.SSLContext.__module__.startswith("truststore")
        try:
            urllib.request.urlopen("https://generativelanguage.googleapis.com/", timeout=15).close()  # noqa: S310
            report["https"] = True
        except urllib.error.HTTPError:
            report["https"] = True  # le serveur a répondu : la connexion sécurisée a marché
        except urllib.error.URLError as e:
            report["https"] = f"{e.reason}"
    report["ok"] = bool("reste_a_debiter_cents" in report["resume"]
                        and ((report["interface"] and report["page"] and report["fenetre"] and report["https"] is True
                             and (report["trousseau"] or sys.platform != "darwin"))
                             or not paths.FROZEN))
    return report


def main(argv: list[str] | None = None) -> int:
    if paths.FROZEN:  # l'OpenSSL embarqué cherche les certificats HTTPS dans un dossier absent du Mac : on livre les nôtres
        import certifi

        os.environ["SSL_CERT_FILE"] = certifi.where()
        try:  # mieux : ceux du trousseau du Mac, comme Safari (antivirus ou réseau qui filtre HTTPS, certificats ajoutés)
            import truststore

            truststore.inject_into_ssl()
        except ImportError:
            pass  # reste certifi
    parser = argparse.ArgumentParser(prog="tickets-courses", description=TITRE)
    parser.add_argument("--navigateur", action="store_true", help="ouvrir l'interface dans le navigateur")
    parser.add_argument("--verifier", action="store_true", help="vérifier le serveur et l'interface, sans fenêtre")
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args(argv)

    if args.verifier:
        try:
            report = verify()
        except Exception as exc:  # le rapport doit toujours être écrit
            report = {"ok": False, "erreur": f"{exc.__class__.__name__}: {exc}"}
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["ok"] else 1

    data_dir = paths.data_dir()
    if paths.FROZEN:
        _log_to_file(data_dir)
    server = LocalServer(data_dir, args.port)
    server.start()

    webview = None
    if not args.navigateur:
        try:
            import webview
        except ImportError:
            print("pywebview n'est pas installé : ouverture dans le navigateur (pip install -e '.[app]').")

    if webview is None:
        import webbrowser

        webbrowser.open(server.url)
        print(f"{TITRE} : {server.url} (Ctrl+C pour quitter)")
        with contextlib.suppress(KeyboardInterrupt):
            while server.thread.is_alive():
                time.sleep(0.5)
        server.stop()
        return 0

    webview.settings["ALLOW_DOWNLOADS"] = True  # bouton « Sauvegarder »
    webview.create_window(TITRE, server.url, width=1280, height=860, min_size=(900, 640), text_select=True)
    webview.start(private_mode=False, storage_path=str(data_dir / "journal" / "fenetre"))
    server.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
