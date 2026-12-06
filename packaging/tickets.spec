# -*- mode: python ; coding: utf-8 -*-
# PyInstaller : « Tickets de courses.app » (macOS) ou dossier TicketsCourses (Windows, pour tester).
#   pyinstaller packaging/tickets.spec --noconfirm
# Avant : pnpm build dans frontend/ (frontend/dist).
import re
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent
VERSION = re.search(r'__version__ = "([^"]+)"', (ROOT / "app" / "__init__.py").read_text("utf-8")).group(1)
ICONE = ROOT / "packaging" / "icone.png"  # converti en .icns par PyInstaller (Pillow)

if not (ROOT / "frontend" / "dist" / "index.html").is_file():
    raise SystemExit("frontend/dist manquant : lancez « pnpm build » dans frontend/.")

a = Analysis(
    [str(ROOT / "app" / "launcher.py")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "frontend" / "dist"), "frontend/dist"), (str(ROOT / "app" / "telephone.html"), "app")],
    hiddenimports=collect_submodules("uvicorn") + collect_submodules("app") + ["multipart", "python_multipart", "webview"],
    excludes=["tkinter", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="TicketsCourses", console=False,
          upx=False, icon=str(ICONE) if ICONE.is_file() else None)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name="TicketsCourses")

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Tickets de courses.app",
        bundle_identifier="fr.ticketsdecourses.app",
        icon=str(ICONE) if ICONE.is_file() else None,
        version=VERSION,
        info_plist={
            "CFBundleDisplayName": "Tickets de courses",
            "CFBundleShortVersionString": VERSION,
            "LSMinimumSystemVersion": "12.0",
            "NSHighResolutionCapable": True,
            "LSApplicationCategoryType": "public.app-category.finance",
            "NSLocalNetworkUsageDescription": "Recevoir les photos de tickets envoyées depuis votre téléphone sur le même Wi-Fi.",
        },
    )
