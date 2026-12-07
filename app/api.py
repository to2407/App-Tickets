"""API locale (FastAPI) servie sur 127.0.0.1 à l'interface."""

from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
import threading
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Annotated, Literal

import segno
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints
from starlette.background import BackgroundTask
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import __version__, gemini, indicateurs, mise_a_jour, paths, recurrentes, sauvegarde
from app.categories import AUTRE, COULEURS
from app.db import Db
from app.lecture import MIMES, Lecture
from app.telephone import ServeurTelephone, create_telephone_app

NomRubrique = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]
TAILLE_MAX_PHOTO = 15 * 1024 * 1024  # Gemini accepte 20 Mo par requête, encodage base64 compris


class TicketIn(BaseModel):
    magasin: str = ""
    date: dt.date | None = None
    montant_cents: int = 0
    categorie: str = AUTRE
    especes: bool = False
    credit: bool = False  # remboursement : de l'argent qui rentre


class TicketPatch(BaseModel):
    magasin: str | None = None
    date: dt.date | None = None
    montant_cents: int | None = None
    categorie: str | None = None
    especes: bool | None = None
    debite: bool | None = None
    statut: Literal["ok"] | None = None  # « Valider » un ticket lu par Gemini


class ReglagesIn(BaseModel):
    gemini_cle: str | None = None
    gemini_modele: str | None = None


class CategorieIn(BaseModel):
    nom: NomRubrique
    couleur: Literal[COULEURS] | None = None


class RecurrenteIn(BaseModel):
    nom: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    montant_cents: int = Field(gt=0)
    categorie: str = AUTRE
    credit: bool = False
    jour: int = Field(ge=1, le=31)


class SoldeIn(BaseModel):
    montant_cents: int


class InstallationIn(BaseModel):
    sauvegarder: bool = True


def ticket_dict(row) -> dict:
    d = dict(row)
    for k in ("especes", "debite", "credit", "auto"):
        d[k] = bool(d[k])
    d["photo_url"] = f"/photos/{d['photo']}" if d["photo"] else None
    return d


def create_app(data_dir: Path, appeler_gemini=gemini.appeler, frontend: Path | None = None,
               aujourdhui: Callable[[], dt.date] = dt.date.today) -> FastAPI:
    data_dir = Path(data_dir)
    photos = data_dir / "photos"
    photos.mkdir(parents=True, exist_ok=True)
    fichier_reglages = data_dir / "reglages.json"
    db = Db(data_dir / "tickets.sqlite")

    def lire_reglages() -> dict:
        try:
            return json.loads(fichier_reglages.read_text("utf-8"))
        except (OSError, ValueError):
            return {}

    app = FastAPI(title="Tickets de courses")
    # Seule l'interface de l'application parle à cette API : un site web ouvert dans le navigateur ne peut
    # ni se faire passer pour 127.0.0.1 (rebinding DNS), ni envoyer l'en-tête X-Tickets sans autorisation CORS.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def depuis_l_application(request, call_next):
        if request.method not in ("GET", "HEAD") and request.headers.get("x-tickets") != "1":
            return JSONResponse({"detail": "Requête refusée : elle ne vient pas de l'application."}, 403)
        return await call_next(request)

    app.state.lecture = Lecture(db, photos, lire_reglages, appeler_gemini)
    app.mount("/photos", StaticFiles(directory=photos), name="photos")

    def get_ticket(c, ticket_id: int) -> dict:
        row = c.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Ticket introuvable")
        return ticket_dict(row)

    def verifier_categorie(c, nom: str, code: int = 422) -> str:
        """Nom exact de la rubrique (« maison » → « Maison ») ; erreur ``code`` si elle n'existe pas."""
        row = c.execute("SELECT nom FROM categories WHERE nom = ?", (nom,)).fetchone()
        if row is None:
            raise HTTPException(code, f"Rubrique introuvable : « {nom} ».")
        return row["nom"]

    @app.post("/api/tickets")
    def creer_ticket(t: TicketIn):
        with db.tx() as c:
            t.categorie = verifier_categorie(c, t.categorie)
            cur = c.execute(
                "INSERT INTO tickets (magasin, date, montant_cents, categorie, especes, credit) VALUES (?, ?, ?, ?, ?, ?)",
                (t.magasin, t.date and t.date.isoformat(), t.montant_cents, t.categorie, t.especes, t.credit))
            return get_ticket(c, cur.lastrowid)

    def enregistrer_photos(photos_envoyees: list[UploadFile]) -> list[dict]:
        """Crée un ticket par photo et le met en file de lecture. Tout ou rien si une photo est refusée."""
        recus = []
        for f in photos_envoyees:
            ext = Path(f.filename or "").suffix.lower()
            if ext not in MIMES:
                raise HTTPException(400, f"« {f.filename} » n'est pas une photo (jpg, png, webp, heic).")
            contenu = f.file.read(TAILLE_MAX_PHOTO + 1)
            if len(contenu) > TAILLE_MAX_PHOTO:
                raise HTTPException(400, f"« {f.filename} » est trop lourde (15 Mo maximum).")
            recus.append((ext, contenu))
        crees = []
        for ext, contenu in recus:
            nom = f"{uuid.uuid4().hex}{ext}"
            (photos / nom).write_bytes(contenu)
            with db.tx() as c:
                cur = c.execute("INSERT INTO tickets (photo, statut) VALUES (?, 'lecture')", (nom,))
                crees.append(get_ticket(c, cur.lastrowid))
        for t in crees:
            app.state.lecture.ajouter(t["id"])
        return crees

    app.state.telephone = create_telephone_app(enregistrer_photos)
    serveur_telephone = ServeurTelephone(app.state.telephone)

    @app.post("/api/tickets/photos")
    def envoyer_photos(photos_envoyees: list[UploadFile] = File(alias="photos")):
        return enregistrer_photos(photos_envoyees)

    @app.post("/api/telephone")
    def ouvrir_telephone():
        url = serveur_telephone.demarrer()
        if url is None:
            raise HTTPException(503, "Cet ordinateur n'est connecté à aucun réseau Wi-Fi.")
        return {"url": url, "qr_svg": segno.make(url, error="m").svg_inline(scale=6, dark="#1f2a1f")}

    @app.get("/api/tickets/{ticket_id}")
    def lire_ticket(ticket_id: int):
        with db.tx() as c:
            return get_ticket(c, ticket_id)

    @app.post("/api/tickets/{ticket_id}/relire")
    def relire_ticket(ticket_id: int):
        with db.tx() as c:
            t = get_ticket(c, ticket_id)
        if not t["photo"]:
            raise HTTPException(400, "Ce ticket n'a pas de photo.")
        app.state.lecture.ajouter(ticket_id)
        return {**t, "statut": "lecture", "note": None}

    @app.get("/api/categories")
    def lister_categories():
        with db.tx() as c:
            rows = c.execute("SELECT nom, couleur, (SELECT COUNT(*) FROM tickets t WHERE t.categorie = categories.nom) "
                             "AS nb_tickets FROM categories ORDER BY nom = ?, rowid", (AUTRE,)).fetchall()
        return [dict(r) for r in rows]

    @app.post("/api/categories")
    def ajouter_categorie(r: CategorieIn):
        with db.tx() as c:
            if c.execute("SELECT 1 FROM categories WHERE nom = ?", (r.nom,)).fetchone():
                raise HTTPException(409, f"La rubrique « {r.nom} » existe déjà.")
            prises = {x[0] for x in c.execute("SELECT couleur FROM categories")}
            n = c.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
            couleur = r.couleur or next((x for x in COULEURS if x not in prises), COULEURS[n % len(COULEURS)])
            c.execute("INSERT INTO categories (nom, couleur) VALUES (?, ?)", (r.nom, couleur))
        return lister_categories()

    @app.put("/api/categories/{nom:path}")  # :path : le nom peut contenir « / »
    def modifier_categorie(nom: str, r: CategorieIn):
        with db.tx() as c:
            nom = verifier_categorie(c, nom, 404)
            if r.nom != nom and nom == AUTRE:
                raise HTTPException(400, "La rubrique « Autre » ne se renomme pas.")
            if r.nom.lower() != nom.lower() and c.execute("SELECT 1 FROM categories WHERE nom = ?", (r.nom,)).fetchone():
                raise HTTPException(409, f"La rubrique « {r.nom} » existe déjà.")
            c.execute("UPDATE categories SET nom = ?, couleur = COALESCE(?, couleur) WHERE nom = ?", (r.nom, r.couleur, nom))
            c.execute("UPDATE tickets SET categorie = ? WHERE categorie = ?", (r.nom, nom))
            c.execute("UPDATE recurrentes SET categorie = ? WHERE categorie = ?", (r.nom, nom))
        return lister_categories()

    @app.delete("/api/categories/{nom:path}")
    def supprimer_categorie(nom: str):
        with db.tx() as c:
            nom = verifier_categorie(c, nom, 404)
            if nom == AUTRE:
                raise HTTPException(400, "La rubrique « Autre » ne se supprime pas.")
            c.execute("UPDATE tickets SET categorie = ? WHERE categorie = ?", (AUTRE, nom))
            c.execute("UPDATE recurrentes SET categorie = ? WHERE categorie = ?", (AUTRE, nom))
            c.execute("DELETE FROM categories WHERE nom = ?", (nom,))
        return lister_categories()

    def recurrente_dict(row) -> dict:
        return {**dict(row), "credit": bool(row["credit"])}

    def get_recurrente(c, rid: int) -> dict:
        row = c.execute("SELECT * FROM recurrentes WHERE id = ?", (rid,)).fetchone()
        if row is None:
            raise HTTPException(404, "Ligne automatique introuvable")
        return recurrente_dict(row)

    @app.get("/api/recurrentes")
    def lister_recurrentes():
        with db.tx() as c:
            recurrentes.generer(c, aujourdhui())
            return [recurrente_dict(r) for r in c.execute("SELECT * FROM recurrentes ORDER BY jour, id")]

    @app.post("/api/recurrentes")
    def ajouter_recurrente(r: RecurrenteIn):
        auj = aujourdhui()
        with db.tx() as c:
            categorie = verifier_categorie(c, r.categorie)
            cur = c.execute("INSERT INTO recurrentes (nom, montant_cents, categorie, credit, jour, prochaine) "
                            "VALUES (?, ?, ?, ?, ?, ?)", (r.nom, r.montant_cents, categorie, r.credit, r.jour,
                                                          recurrentes.a_partir_de(auj, r.jour, auj).isoformat()))
            recurrentes.generer(c, auj)  # le jour choisi est aujourd'hui : la ligne arrive tout de suite
            return get_recurrente(c, cur.lastrowid)

    @app.put("/api/recurrentes/{rid}")
    def modifier_recurrente(rid: int, r: RecurrenteIn):
        auj = aujourdhui()
        with db.tx() as c:
            recurrentes.generer(c, auj)  # mois manqués rattrapés avant de recalculer l'échéance
            avant = get_recurrente(c, rid)
            categorie = verifier_categorie(c, r.categorie)
            # Même mois que l'échéance prévue : une ligne déjà ajoutée ce mois-ci n'est pas refaite.
            prochaine = recurrentes.a_partir_de(dt.date.fromisoformat(avant["prochaine"]), r.jour, auj)
            c.execute("UPDATE recurrentes SET nom = ?, montant_cents = ?, categorie = ?, credit = ?, jour = ?, "
                      "prochaine = ? WHERE id = ?", (r.nom, r.montant_cents, categorie, r.credit, r.jour,
                                                     prochaine.isoformat(), rid))
            recurrentes.generer(c, auj)
            return get_recurrente(c, rid)

    @app.delete("/api/recurrentes/{rid}")
    def supprimer_recurrente(rid: int):
        with db.tx() as c:
            r = get_recurrente(c, rid)
            c.execute("DELETE FROM recurrentes WHERE id = ?", (rid,))  # les lignes déjà ajoutées restent
        return r

    @app.get("/api/reglages")
    def voir_reglages():
        r = lire_reglages()
        return {"gemini_cle_definie": bool(r.get("gemini_cle")),
                "gemini_modele": gemini.modele(r)}

    @app.put("/api/reglages")
    def modifier_reglages(r: ReglagesIn):
        reglages = {**lire_reglages(), **{k: v.strip() for k, v in r.model_dump(exclude_unset=True).items() if v is not None}}
        fichier_reglages.write_text(json.dumps(reglages, ensure_ascii=False, indent=2), "utf-8")
        return voir_reglages()

    @app.patch("/api/tickets/{ticket_id}")
    def modifier_ticket(ticket_id: int, p: TicketPatch):
        champs = p.model_dump(exclude_unset=True)
        if champs.get("date"):
            champs["date"] = champs["date"].isoformat()
        if set(champs) - {"debite"}:
            champs["statut"] = "ok"  # corrigé ou validé par la personne
        with db.tx() as c:
            get_ticket(c, ticket_id)
            if champs.get("categorie") is not None:
                champs["categorie"] = verifier_categorie(c, champs["categorie"])
            if "debite" in champs:  # pour le vérifieur : coché pendant quel pointage
                champs["debite_pendant"] = c.execute("SELECT MAX(id) FROM soldes").fetchone()[0] if champs["debite"] else None
            if champs:
                # Noms de colonnes : uniquement ceux du modèle TicketPatch.
                sets = ", ".join(f"{k} = ?" for k in champs)
                c.execute(f"UPDATE tickets SET {sets} WHERE id = ?", (*champs.values(), ticket_id))  # noqa: S608
            return get_ticket(c, ticket_id)

    @app.get("/api/tickets")
    def lister_tickets(debite: bool | None = None, q: str = "", categorie: str | None = None,
                       du: dt.date | None = None, au: dt.date | None = None):
        where, args = ["1"], []
        if debite is not None:
            where.append("debite = ?"); args.append(debite)
        if q:
            where.append("magasin LIKE ?"); args.append(f"%{q}%")  # LIKE ignore la casse (ASCII)
        if categorie:
            where.append("categorie = ?"); args.append(categorie)
        if du:
            where.append("date >= ?"); args.append(du.isoformat())
        if au:
            where.append("date <= ?"); args.append(au.isoformat())
        with db.tx() as c:
            recurrentes.generer(c, aujourdhui())
            rows = c.execute(f"SELECT * FROM tickets WHERE {' AND '.join(where)} "  # noqa: S608
                             "ORDER BY date IS NULL DESC, date DESC, id DESC", args).fetchall()
        return [ticket_dict(r) for r in rows]

    @app.delete("/api/tickets/{ticket_id}")
    def supprimer_ticket(ticket_id: int):
        with db.tx() as c:
            t = get_ticket(c, ticket_id)
            c.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
        if t["photo"]:
            (photos / t["photo"]).unlink(missing_ok=True)
        return t

    @app.post("/api/soldes")
    def saisir_solde(s: SoldeIn):
        with db.tx() as c:
            # Fige le solde réel du pointage précédent tel qu'il était à la fin de ce pointage.
            c.execute("UPDATE soldes SET solde_reel_cents = montant_cents - ? WHERE id = (SELECT MAX(id) FROM soldes)",
                      (indicateurs.en_attente(c),))
            c.execute("INSERT INTO soldes (montant_cents) VALUES (?)", (s.montant_cents,))
        return resume()

    @app.get("/api/resume")
    def resume():
        auj = aujourdhui()
        fin_mois = recurrentes.echeance(auj.year, auj.month, 31)
        with db.tx() as c:
            recurrentes.generer(c, auj)
            solde = c.execute("SELECT montant_cents, saisi_le FROM soldes ORDER BY id DESC LIMIT 1").fetchone()
            reste, recevoir = indicateurs.reste_a_debiter(c), indicateurs.a_recevoir(c)
            mouvements = indicateurs.mouvements_depuis_solde(c)
            # Lignes automatiques des jours suivants ce mois-ci ; celles déjà arrivées sont dans les tickets.
            a_venir = [recurrente_dict(r) for r in c.execute(
                "SELECT * FROM recurrentes WHERE prochaine <= ? ORDER BY prochaine, id", (fin_mois.isoformat(),))]
            avec_lignes_auto = c.execute("SELECT 1 FROM recurrentes LIMIT 1").fetchone() is not None
        banque = solde["montant_cents"] if solde else None
        reel = None if banque is None else banque - reste + recevoir
        prevu = sum(l["montant_cents"] if l["credit"] else -l["montant_cents"] for l in a_venir)
        return {
            "solde_banque_cents": banque,
            "solde_saisi_le": solde["saisi_le"] if solde else None,
            "reste_a_debiter_cents": reste,
            "a_recevoir_cents": recevoir,
            "mouvements_depuis_solde_cents": mouvements,
            "solde_reel_cents": reel,
            "a_venir": a_venir,
            "fin_mois": fin_mois.isoformat(),
            "prevu_fin_mois_cents": reel + prevu if reel is not None and avec_lignes_auto else None,
            "version": __version__,
        }

    @app.get("/api/sauvegarde")
    def telecharger_sauvegarde():
        fd, chemin = tempfile.mkstemp(suffix=".zip")
        os.close(fd)
        sauvegarde.creer(db.path, photos, Path(chemin))
        return FileResponse(chemin, media_type="application/zip",
                            filename=f"tickets-courses-{dt.date.today().isoformat()}.zip",
                            background=BackgroundTask(os.unlink, chemin))

    @app.post("/api/restauration")
    def restaurer_sauvegarde(fichier: UploadFile):
        app.state.lecture.attendre()  # pas de lecture Gemini en cours pendant le remplacement
        try:
            sauvegarde.restaurer(fichier.file, db.path, photos, data_dir / "sauvegardes")
        except sauvegarde.SauvegardeInvalide as e:
            raise HTTPException(400, str(e)) from e
        db.preparer()  # sauvegarde d'avant les rubriques : on remet celles de départ
        app.state.lecture.reprendre()
        return resume()

    @app.get("/api/indicateurs")
    def voir_indicateurs(mois: str = Query(default_factory=lambda: dt.date.today().strftime("%Y-%m"),
                                           pattern=r"^\d{4}-(0[1-9]|1[0-2])$")):
        with db.tx() as c:
            recurrentes.generer(c, aujourdhui())
            return indicateurs.calculer(c, mois)

    @app.get("/api/mise-a-jour")
    def chercher_mise_a_jour():
        try:
            return {**mise_a_jour.verifier(__version__, lire=mise_a_jour.lire_json), "automatique": paths.FROZEN}
        except mise_a_jour.ErreurMiseAJour as e:
            raise HTTPException(400, str(e)) from e

    @app.post("/api/mise-a-jour/installer")
    def installer_mise_a_jour(choix: InstallationIn):
        """Sauvegarde (si demandé), télécharge et prépare la nouvelle version, puis ferme l'application."""
        try:
            info = mise_a_jour.verifier(__version__, lire=mise_a_jour.lire_json)
            if not info["disponible"]:
                raise HTTPException(400, "Vous avez déjà la dernière version.")
            if choix.sauvegarder:
                dossier = data_dir / "sauvegardes"
                dossier.mkdir(exist_ok=True)
                sauvegarde.creer(db.path, photos, dossier / f"avant-mise-a-jour-{dt.datetime.now():%Y-%m-%d_%H%M%S}.zip")
            mise_a_jour.installer(info["fichier"], installee=paths.FROZEN, journal_dir=data_dir / "journal")
        except mise_a_jour.ErreurMiseAJour as e:
            raise HTTPException(400, str(e)) from e
        threading.Thread(target=mise_a_jour.fermer_application, daemon=True).start()
        return {"version": info["derniere"]}

    if frontend and frontend.is_dir():  # interface construite (pnpm build), montée après l'API
        app.mount("/", StaticFiles(directory=frontend, html=True), name="interface")
    return app
