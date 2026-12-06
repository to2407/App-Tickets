"""Serveur de démonstration pour les captures du guide : données 100 % fictives.

    .venv/Scripts/python.exe docs/guide/serveur_demo.py <dossier-vide> [port]

Crée des tickets inventés (avec de fausses photos de tickets) dans <dossier-vide>,
puis sert l'appli sur http://127.0.0.1:<port>/ (8765 par défaut). Ne touche jamais Documents/TicketsCourses.
"""

from __future__ import annotations

import random
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.launcher import LocalServer  # noqa: E402

# (magasin, date, euros, catégorie, espèces, débité)
TICKETS = [
    ("Lidl", "2026-12-05", 47.82, "Alimentation", False, False),
    ("Pharmacie du Marché", "2026-12-04", 12.40, "Hygiène & santé", False, False),
    ("Boulangerie Martin", "2026-12-04", 6.80, "Alimentation", True, False),
    ("Total Énergies", "2026-12-03", 58.10, "Carburant & transport", False, False),
    ("Carrefour Market", "2026-12-02", 83.15, "Alimentation", False, False),
    ("Action", "2026-12-01", 19.96, "Maison", False, True),
    ("Intermarché", "2026-11-28", 64.37, "Alimentation", False, True),
    ("Decathlon", "2026-11-26", 34.99, "Loisirs", False, True),
    ("Leclerc", "2026-11-22", 112.48, "Alimentation", False, True),
    ("Kiabi", "2026-11-19", 42.00, "Vêtements", False, True),
    ("Marché de la place", "2026-11-15", 18.50, "Alimentation", True, False),
    ("Lidl", "2026-11-12", 38.74, "Alimentation", False, True),
    ("Monoprix", "2026-11-08", 27.15, "Hygiène & santé", False, True),
    ("Esso", "2026-11-05", 61.20, "Carburant & transport", False, True),
    ("Carrefour Market", "2026-11-02", 76.93, "Alimentation", False, True),
]
PHOTOS = {"Lidl", "Carrefour Market", "Pharmacie du Marché", "Total Énergies", "Intermarché"}


def fausse_photo(dossier: Path, nom: str, magasin: str, date: str, total: float) -> None:
    """Un ticket de caisse dessiné, pour que les vignettes ressemblent à de vraies photos."""
    img = Image.new("RGB", (360, 560), "#efe9dc")
    papier = Image.new("RGB", (280, 520), "#fbfaf6")
    d = ImageDraw.Draw(papier)
    try:
        grand, petit = ImageFont.truetype("consolab.ttf", 22), ImageFont.truetype("consola.ttf", 15)
    except OSError:
        grand = petit = ImageFont.load_default()
    d.text((140, 30), magasin.upper()[:18], font=grand, fill="#222", anchor="mm")
    d.text((140, 58), date[8:] + "/" + date[5:7] + "/" + date[:4], font=petit, fill="#444", anchor="mm")
    rnd = random.Random(nom)
    y = 100
    for article in rnd.sample(["PAIN", "LAIT 1L", "POMMES", "PATES", "CAFE", "YAOURTS", "RIZ", "BEURRE",
                               "TOMATES", "SAVON", "EAU X6", "FROMAGE"], 8):
        d.text((24, y), article, font=petit, fill="#333")
        d.text((256, y), f"{rnd.uniform(0.9, 6):.2f}", font=petit, fill="#333", anchor="ra")
        y += 30
    d.line((24, y + 10, 256, y + 10), fill="#999", width=1)
    d.text((24, y + 26), "TOTAL EUR", font=grand, fill="#111")
    d.text((256, y + 26), f"{total:.2f}".replace(".", ","), font=grand, fill="#111", anchor="ra")
    img.paste(papier.rotate(-3, expand=False, fillcolor="#efe9dc"), (40, 20))
    img.save(dossier / nom, quality=85)


def remplir(data: Path) -> None:
    from app.db import Db

    (data / "photos").mkdir(parents=True, exist_ok=True)
    db = Db(data / "tickets.sqlite")
    with db.tx() as c:
        if c.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]:
            return  # déjà rempli
        for i, (magasin, date, euros, cat, especes, debite) in enumerate(TICKETS):
            photo = f"demo-{i}.jpg" if magasin in PHOTOS else None
            if photo:
                fausse_photo(data / "photos", photo, magasin, date, euros)
            c.execute("INSERT INTO tickets (magasin, date, montant_cents, categorie, especes, debite, photo) "
                      "VALUES (?, ?, ?, ?, ?, ?, ?)", (magasin, date, round(euros * 100), cat, especes, debite, photo))
        # Mois précédents, pour la courbe des indicateurs.
        rnd = random.Random(7)
        for mois in ("2026-06", "2026-07", "2026-08", "2026-09", "2026-10"):
            for _ in range(9):
                c.execute("INSERT INTO tickets (magasin, date, montant_cents, categorie, debite) VALUES (?, ?, ?, ?, 1)",
                          (rnd.choice(["Lidl", "Leclerc", "Carrefour Market", "Intermarché", "Action"]),
                           f"{mois}-{rnd.randint(1, 28):02d}", rnd.randint(1500, 9500),
                           rnd.choice(["Alimentation", "Alimentation", "Maison", "Hygiène & santé", "Loisirs"])))
        c.execute("INSERT INTO soldes (montant_cents, solde_reel_cents, saisi_le) VALUES (95230, 81240, '2026-11-20 19:02:00')")
        c.execute("INSERT INTO soldes (montant_cents, saisi_le) VALUES (74215, '2026-12-05 18:40:00')")


if __name__ == "__main__":
    dossier = Path(sys.argv[1])
    remplir(dossier)
    serveur = LocalServer(dossier, int(sys.argv[2]) if len(sys.argv) > 2 else 8765)
    serveur.start()
    print("prêt", serveur.url, flush=True)
    while serveur.thread.is_alive():
        time.sleep(0.5)
