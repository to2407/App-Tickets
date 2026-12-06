#!/bin/bash
# Construit « Tickets de courses.app » puis l'image disque. Prérequis : Python 3.11+, Node 22+, pnpm.
set -euo pipefail
cd "$(dirname "$0")/.."

(cd frontend && pnpm install --frozen-lockfile && pnpm test && pnpm build)
python -m pip install -e ".[app,build]" pillow
python -m PyInstaller packaging/tickets.spec --noconfirm --clean

APP="dist/Tickets de courses.app"
# Signature ad hoc (pas de compte développeur Apple) : nécessaire sur Apple Silicon.
codesign --force --deep --sign - "$APP"
"$APP/Contents/MacOS/TicketsCourses" --verifier

STAGE="dist/dmg"
rm -rf "$STAGE" "dist/Tickets-de-courses-macOS.dmg" && mkdir -p "$STAGE"
ditto "$APP" "$STAGE/Tickets de courses.app"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname "Tickets de courses" -srcfolder "$STAGE" -ov -format UDZO "dist/Tickets-de-courses-macOS.dmg"
echo "Créé : dist/Tickets-de-courses-macOS.dmg"
