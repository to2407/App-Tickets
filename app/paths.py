"""Emplacements : ressources livrées (dépôt ou dossier PyInstaller) et données de la personne."""

from __future__ import annotations

import os
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
RESOURCES = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
FRONTEND_DIST = RESOURCES / "frontend" / "dist"


def data_dir() -> Path:
    """Documents/TicketsCourses (ou le dossier donné par TICKETSCOURSES_DATA)."""
    configured = os.environ.get("TICKETSCOURSES_DATA")
    if configured:
        path = Path(configured).expanduser()
    else:
        documents = Path.home() / "Documents"
        path = (documents if documents.is_dir() else Path.home()) / "TicketsCourses"
    path.mkdir(parents=True, exist_ok=True)
    return path
