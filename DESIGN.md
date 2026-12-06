---
name: Tickets de courses
description: The real balance, chalked on the greengrocer's slate.
colors:
  ardoise: "#24302a"
  ardoise-2: "#2f3d36"
  craie: "#f1f0e8"
  craie-douce: "#c9cec6"
  jaune: "#f2c94c"
  fond: "#f3f4f0"
  carte: "#ffffff"
  filet: "#e1e4dd"
  encre: "#1d2420"
  encre-2: "#56615a"
  danger: "#b3261e"
  succes: "#1f6b3a"
  solde-negatif: "#ffb4a8"
  cat-alimentation: "#4f9e5e"
  cat-maison: "#d97aa0"
  cat-hygiene-sante: "#3f86d4"
  cat-carburant-transport: "#e07f4f"
  cat-vetements: "#8c78d4"
  cat-loisirs: "#1fa58f"
  cat-autre: "#9aa19b"
typography:
  craie-solde:
    fontFamily: "Kalam, Bradley Hand, cursive"
    fontSize: "64px"
    fontWeight: 700
    lineHeight: 1.05
    letterSpacing: "-0.01em"
  craie-moyen:
    fontFamily: "Kalam, Bradley Hand, cursive"
    fontSize: "28px"
    fontWeight: 700
    lineHeight: 1.05
  headline:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Arial, sans-serif"
    fontSize: "28px"
    fontWeight: 700
    letterSpacing: "-0.02em"
  title:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Arial, sans-serif"
    fontSize: "18px"
    fontWeight: 650
  montant:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Arial, sans-serif"
    fontSize: "17px"
    fontWeight: 650
    fontFeature: "tnum"
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Arial, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.45
    fontFeature: "tnum"
  label:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 400
rounded:
  case: "5px"
  controle: "8px"
  rayon: "10px"
  bloc: "12px"
  depot: "14px"
  pilule: "99px"
spacing:
  rangee: "8px"
  controles: "10px"
  colonne: "16px"
  ecran: "20px"
  rail: "24px"
  travail: "44px"
components:
  rail:
    backgroundColor: "{colors.ardoise}"
    textColor: "{colors.craie}"
    padding: "28px 24px"
    width: "320px"
  rail-nav-item:
    textColor: "{colors.craie}"
    rounded: "{rounded.controle}"
    padding: "10px 12px"
  rail-nav-item-hover:
    backgroundColor: "{colors.ardoise-2}"
  button:
    backgroundColor: "{colors.carte}"
    textColor: "{colors.encre}"
    rounded: "{rounded.controle}"
    padding: "0 14px"
    height: "40px"
  button-principal:
    backgroundColor: "{colors.ardoise}"
    textColor: "{colors.craie}"
    rounded: "{rounded.controle}"
    padding: "0 14px"
    height: "40px"
  button-principal-hover:
    backgroundColor: "{colors.ardoise-2}"
  button-danger:
    backgroundColor: "{colors.carte}"
    textColor: "{colors.danger}"
  input:
    backgroundColor: "{colors.carte}"
    textColor: "{colors.encre}"
    rounded: "{rounded.controle}"
    padding: "0 11px"
    height: "40px"
  case-debite:
    backgroundColor: "{colors.carte}"
    rounded: "{rounded.case}"
    size: "22px"
  case-debite-checked:
    backgroundColor: "{colors.ardoise}"
    textColor: "{colors.craie}"
  ticket-row:
    backgroundColor: "{colors.carte}"
    textColor: "{colors.encre}"
    rounded: "{rounded.rayon}"
    padding: "10px 12px 10px 10px"
  pastille:
    textColor: "{colors.encre}"
    rounded: "{rounded.pilule}"
    padding: "3px 10px 3px 8px"
  bloc:
    backgroundColor: "{colors.carte}"
    rounded: "{rounded.bloc}"
    padding: "22px 24px"
  infobulle:
    backgroundColor: "{colors.ardoise}"
    textColor: "{colors.craie}"
    rounded: "{rounded.controle}"
    padding: "7px 11px"
---

# Design System: Tickets de courses

## Overview

**Creative North Star: "L'ardoise du primeur"**

The one number that matters, the real balance, is written in chalk on a green-black slate, the way a greengrocer chalks the price of the day. A sticky slate rail on the left carries that number and the four screens; everything to its right is a quiet, cool-grey work surface of white rows on hairline borders, built for pointing tickets off one by one with a phone in the other hand. The chalk is the only hand-made gesture in the system; the rest is calm system type, tabular figures and right-aligned money.

The world refuses the standard budget dashboard of three stat cards. Density is that of a working list, not a report: rows are compact, controls are 40px tall, and the primary action on the main screen is a single checkbox. Motion exists to show money moving: a chalk stroke strikes a debited amount and the balance is rewritten on the slate.

**Key Characteristics:**
- A 320px sticky slate rail (260px under 1180px wide) holding the chalked balance, the bank balance, the amount still to be debited, and the navigation.
- Kalam 700, self-hosted, only for the rail's amounts; system sans everywhere else.
- Chalk yellow means exactly one thing: money not yet debited.
- One fixed colour per shopping category, carried from the row's pill to every chart.
- Flat white rows on a cool grey ground; depth comes from hairlines, not shadows.

## Colors

A two-material palette: green-black slate with off-white chalk on the rail, cool grey ground with white paper rows and green-grey ink in the work area, plus one reserved chalk yellow.

### Primary
- **Slate Green-Black** (`ardoise`): the rail background, the primary button, the checked Débité box, the chalk strike line, the real-balance line in charts, the selected month bar, the tooltip, and the global focus outline. It is the system's one strong colour.
- **Slate Lifted** (`ardoise-2`): hover state for anything slate (rail nav item, primary button, checked box).

### Secondary
- **Chalk Yellow** (`jaune`): reserved. The rail's « Reste à débiter » amount, the 3px underline under each amount not yet debited, and the gap area between bank and real balance in the balance chart (at 40% opacity; 60% in its legend key).

### Tertiary
- **Category chalks** (`cat-alimentation`, `cat-maison`, `cat-hygiene-sante`, `cat-carburant-transport`, `cat-vetements`, `cat-loisirs`, `cat-autre`): a fixed mid-tone set, chosen to stay separable for colour-blind readers. Each category keeps its colour everywhere: as the dot and a 13% oklab tint in the row's pill, and as the bar and dot in the category chart. The person can add, rename and recolour categories in Réglages; colours come only from the `COULEURS` palette (`frontend/src/api.js`, mirrored in `app/categories.py`), which adds Brun `#a8765a` and Indigo `#5f6fb0` and never yellow or red. Each category's colour is read from `/api/categories`.

### Neutral
- **Chalk White** (`craie`): text and amounts on the slate; checkmark stroke in the checked box.
- **Soft Chalk** (`craie-douce`): secondary text on the slate (legends « Solde réel », « Banque », brand name, help text).
- **Cool Ground** (`fond`): the work-area background.
- **Paper** (`carte`): ticket rows, cards, blocks, inputs, buttons.
- **Hairline** (`filet`): row and card borders, table rules, the edit-panel divider.
- **Ink** (`encre`): primary text.
- **Ink Grey** (`encre-2`): secondary text, dates, labels, chart axis text, debited amounts.
- **Danger Red** (`danger`) and **Success Green** (`succes`): error and confirmation messages and the destructive button's text only.
- **Negative Chalk** (`solde-negatif`): the chalked real balance when it is below zero.

### Named Rules
**The Chalk Yellow Rule.** Yellow marks money not yet debited and nothing else: no highlights, no warnings, no decoration. If an amount has been debited or paid in cash, it loses its yellow.

**The One Colour Per Category Rule.** A category's colour is stored with the category (`/api/categories`, picked from `COULEURS`) and reused wherever the category appears; never pick chart colours independently.

**The Slate Is Structure Rule.** Slate is the frame and the primary action, not an accent. Chart bars in their resting state use a muted slate grey (#7d8c83) so the selected month in full slate stands out.

## Typography

**Display Font:** Kalam 700 (with Bradley Hand, cursive), self-hosted woff2
**Body Font:** System sans (-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, Arial)

**Character:** A single handwritten voice, the chalk, set against an unobtrusive native UI. The contrast is the point: the hand only writes the money on the slate.

### Hierarchy
- **Chalk Balance** (700, 64px max, 1.05): the real balance in the rail. Sized in container units on the rail's figures block, min(64px, 16 to 24cqi depending on string length), so long amounts never wrap. A faint chalk glow (`text-shadow: 0 0 1px` chalk at 45%).
- **Chalk Medium** (700, 28px, 1.05): the bank balance and the amount still to be debited in the rail.
- **Headline** (700, 28px, -0.02em): screen titles (« À pointer », « Historique »...).
- **Title** (650, 18px): section titles; figure captions in chart cards use 650 at body size.
- **Amount** (650, 17px, tabular): ticket amounts, right-aligned.
- **Body** (400, 15px, 1.45, tabular figures on the root): all UI text. Summary prose in Indicateurs runs 18px/1.55, max 70ch.
- **Label** (400, 13px): field labels in Ink Grey, rail legends in Soft Chalk, chart text, dates. Pills and helper text use 12.5px.

### Named Rules
**The Chalk Only On Slate Rule.** Kalam appears only for the large amounts on the slate rail. Headings, buttons and in-row amounts stay in system type.

**The Tabular Money Rule.** Every amount uses tabular figures (set on `:root`) and aligns right, in French format (1 234,56 €).

## Layout

A two-column app grid: the 320px sticky slate rail at full viewport height, then a work area padded 32px 44px 64px. Screens stack vertically with 20px gaps inside a 1100px max width (720px for narrow screens such as Réglages). Screen headers put the title and its controls on one line, wrapping when needed.

The ticket list is a 6-column grid row (56px thumbnail, flexible store and date, category pill, 120px amount, 104px Débité, 36px menu) with 16px gutters and 8px between rows. The edit panel opens inside the row, spanning all columns under a hairline.

Indicateurs uses a 12-column grid with 16px gaps; chart cards span 12, 7 or 5 columns.

Under 1180px wide (minimum supported window: 900px), the rail narrows to 260px, the work padding drops to 28px, chart cards go full width, the ticket row drops its category pill, and the edit fields go to two columns.

The phone upload page (`app/telephone.html`) reuses the slate header, chalk text, cool ground and button language at 17px base for touch, with a 4-column square photo grid.

## Elevation & Depth

Mostly flat. Depth comes from the slate/ground contrast and 1px hairlines. Ticket rows carry a barely-there contact shadow; only overlays are lifted.

### Shadow Vocabulary
- **Row contact** (`box-shadow: 0 1px 2px rgb(29 36 32 / 5%)`): ticket rows only.
- **Tooltip** (`box-shadow: 0 6px 18px rgb(20 28 24 / 25%)`): the slate chart tooltip.
- **Dialog** (`box-shadow: 0 20px 60px rgb(20 28 24 / 30%)`): photo viewer and QR panel, over a slate-tinted backdrop at 55%.

### Named Rules
**The Hairline Before Shadow Rule.** Cards and blocks separate with a 1px Hairline border on Paper; shadows are reserved for floating layers.

## Shapes

Gently rounded, small radii that grow with the size of the surface: 5px on the Débité box, 8px on controls and nav items, 10px on ticket rows, 12px on cards and blocks, 14px on the drop zone and dialogs, full pills for category pills and the « À vérifier » badge. The drop zone is the only dashed border (2px). Icons are one hand-drawn family: 24px grid, 1.75 stroke, round caps.

## Components

### Buttons
Plain, tactile, quiet.
- **Shape:** 8px corners, 40px tall, 14px side padding, weight 550, icon then label with an 8px gap.
- **Default:** Paper with a light grey-green border (#c3cac1); hover lifts to a pale wash (#eceee9).
- **Principal:** slate fill, chalk text; hover to Slate Lifted. One per screen header (« Ajouter des tickets »).
- **Danger:** default button with Danger Red text.
- **Icon button:** 36px square, transparent, Ink Grey icon; hover gets the pale wash.
- **Focus:** 2px slate outline, 2px offset (chalk outline inside the rail).

### Chips
- **Category pill:** full pill, 12.5px, 13% tint of the category colour on white, with an 8px dot in the full colour.
- **« À vérifier » badge:** 11.5px semibold pill on a pale blue (#e7ebf6) with dark blue text (#2c3e73), marking what the AI read and has not been confirmed.

### Cards / Containers
- **Corner Style:** 12px (blocks and chart cards), 10px (ticket rows).
- **Background:** Paper on Cool Ground.
- **Shadow Strategy:** none, see Elevation.
- **Border:** 1px Hairline.
- **Internal Padding:** 22px 24px for Réglages blocks, 18px 20px for chart cards.

### Inputs / Fields
- **Style:** Paper, 1px #c8cec5 border, 8px corners, 40px tall; labels sit above in 13px Ink Grey. Selects carry an inline slate chevron.
- **Focus:** border turns slate with a 2px slate outline at zero offset.

### Navigation
Rail navigation sits at the bottom of the slate: icon plus label in 15px chalk, 10px 12px padding, 8px corners. Hover fills with Slate Lifted; the current page gets a 13% chalk wash and weight 600.

### Débité Checkbox (signature)
An authored 22px box: 2px slate border, 5px corners, Paper fill; checked, it fills slate with a chalk checkmark. Checking it triggers the signature motion: a 3px slate chalk line, tilted -4deg, draws across the amount from the left (0.4s, cubic-bezier(0.16, 1, 0.3, 1)); the amount's yellow underline goes; the rail's balance is rewritten by a left-to-right clip-path reveal (0.6s, same curve). Focus then moves to the next ticket row; Space checks, arrow keys move between rows. With reduced motion, animations and transitions are off and the strike line is shown drawn.

### Ticket Row
White row on a hairline: photo thumbnail (56px, zoom-in cursor), store over date, category pill, amount (yellow underline while not debited, Ink Grey once debited), Débité box, menu. While Gemini is reading, the row dims to #fafbf8 and the store name to Ink Grey.

### Charts
Inline SVG on Paper cards with a disclosure table of the data below each chart. Real balance is a 2px slate line, bank balance a 2px dashed grey (#8a918c), and the gap between them a Chalk Yellow area. Month bars rest in muted slate grey and turn full slate when selected. The tooltip is a small slate card in chalk text.

## Do's and Don'ts

### Do:
- **Do** keep the real balance in Kalam 700 on the slate, sized in container units so it never wraps.
- **Do** use Chalk Yellow (#f2c94c) only for money not yet debited: the rail's « reste à débiter », the 3px amount underline, the chart gap area.
- **Do** take every category colour from the loaded categories (`couleurCategorie` in `frontend/src/api.js`).
- **Do** set amounts in tabular figures, right-aligned, in French euro format.
- **Do** separate surfaces with 1px Hairline borders on Paper over Cool Ground.
- **Do** keep the strike-and-rewrite motion under `prefers-reduced-motion` handling: show the end state, skip the animation.

### Don't:
- **Don't** build the three-stat-card budget dashboard; the slate holds the numbers.
- **Don't** use Kalam outside the rail's amounts.
- **Don't** use yellow for warnings, highlights, focus or decoration.
- **Don't** invent per-chart colours for categories.
- **Don't** add shadows to cards or blocks; only floating layers lift.
