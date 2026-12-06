"""Lecture d'un ticket de caisse par Gemini (API REST, clé gratuite de Google AI Studio)."""

from __future__ import annotations

import base64
import datetime as dt
import json
import re
import urllib.error
import urllib.request

from app.categories import AUTRE

MODELE_PAR_DEFAUT = "gemini-flash-lite-latest"  # 4 s par ticket, sans réflexion
# Ancien réglage par défaut des versions 0.1.x : ce modèle « réfléchit » avant de répondre, 30 s à plus de 90 s,
# souvent surchargé (mesuré le 6/12/2026 sur un vrai ticket, même résultat que le modèle rapide).
ANCIENS_DEFAUTS = {"gemini-flash-latest"}


def modele(reglages: dict) -> str:
    choisi = reglages.get("gemini_modele") or ""
    return MODELE_PAR_DEFAUT if choisi in ("", *ANCIENS_DEFAUTS) else choisi


def prompt(categories: list[str]) -> str:
    return (
        "Voici la photo d'un ticket de caisse français. Donne : le nom du magasin (court, ex. « Carrefour Market »), "
        "la date d'achat au format AAAA-MM-JJ, le montant TOTAL payé en euros (nombre), la catégorie la plus "
        f"probable parmi : {', '.join(categories)}, et especes = true seulement si le ticket indique un paiement "
        "en espèces. Mets null pour ce qui est illisible."
    )


def schema(categories: list[str]) -> dict:
    return {
        "type": "OBJECT",
        "properties": {
            "magasin": {"type": "STRING", "nullable": True},
            "date": {"type": "STRING", "nullable": True},
            "montant": {"type": "NUMBER", "nullable": True},
            "categorie": {"type": "STRING", "enum": list(categories)},
            "especes": {"type": "BOOLEAN"},
        },
        "required": ["magasin", "date", "montant", "categorie", "especes"],
    }

CLE_REFUSEE = "Clé Gemini refusée : vérifiez-la dans Réglages."
ERREURS = {
    400: "Gemini n'a pas pu lire cette photo (format ou taille) : remplissez le ticket à la main.",
    403: CLE_REFUSEE,
    404: "Modèle Gemini introuvable : changez-le dans Réglages.",
    429: "Quota gratuit Gemini épuisé pour le moment : réessayez plus tard (bouton « Relire »).",
    503: "Gemini est surchargé en ce moment : réessayez dans quelques minutes (bouton « Relire »).",
}


def appeler(cle: str, modele: str, image: bytes, mime: str, categories: list[str]) -> dict:
    """Envoie la photo à Gemini (à classer dans ``categories``) ; renvoie le corps JSON de la réponse. Erreurs en français."""
    corps = {
        "contents": [{"parts": [
            {"inline_data": {"mime_type": mime, "data": base64.b64encode(image).decode("ascii")}},
            {"text": prompt(categories)},
        ]}],
        "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema(categories)},
    }
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{modele}:generateContent",
        data=json.dumps(corps).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": cle},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as r:  # noqa: S310 (URL fixe en https)
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # Gemini répond 400 aussi bien pour une clé invalide que pour une photo refusée.
        if e.code == 400 and re.search(r"api[ _]key", e.read().decode("utf-8", "replace"), re.I):
            raise RuntimeError(CLE_REFUSEE) from e
        raise RuntimeError(ERREURS.get(e.code, f"Gemini a répondu une erreur ({e.code}).")) from e
    except (urllib.error.URLError, TimeoutError) as e:
        if isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError):
            raise RuntimeError("Gemini met trop de temps à répondre : réessayez (bouton « Relire »).") from e
        raise RuntimeError(f"Gemini injoignable : vérifiez la connexion internet. (Détail : {getattr(e, 'reason', e)})") from e


def interpreter(reponse: dict, categories: list[str]) -> dict:
    """Champs du ticket à partir de la réponse de Gemini ; ce qui est douteux devient vide."""
    try:
        texte = reponse["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as e:
        raise RuntimeError("Gemini n'a pas su lire ce ticket.") from e
    texte = re.sub(r"^```(?:json)?\s*|\s*```$", "", texte.strip())
    try:
        d = json.loads(texte)
    except json.JSONDecodeError as e:
        raise RuntimeError("Gemini n'a pas su lire ce ticket.") from e
    if not isinstance(d, dict):
        raise RuntimeError("Gemini n'a pas su lire ce ticket.")
    return {
        "magasin": str(d.get("magasin") or "").strip()[:80],
        "date": _date(d.get("date")),
        "montant_cents": _cents(d.get("montant")),
        "categorie": d.get("categorie") if d.get("categorie") in categories else AUTRE,
        "especes": d.get("especes") is True,
    }


def _date(v) -> str | None:
    try:
        return dt.date.fromisoformat(str(v)).isoformat()
    except ValueError:
        return None


def _cents(v) -> int:
    try:
        return round(float(str(v).replace(",", ".").replace("€", "").strip()) * 100)
    except ValueError:
        return 0
