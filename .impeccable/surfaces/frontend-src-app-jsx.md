---
version: 1
slug: "frontend-src-app-jsx"
primary_target: "frontend/src/App.jsx"
related_targets: ["frontend/src/styles.css","app/telephone.html"]
---

# Surface : application « Tickets de courses » (À pointer, Historique, Indicateurs, Réglages, page téléphone)

Mode : Operate. Une personne sur son Mac pointe ses tickets contre l'appli bancaire de son téléphone, puis consulte historique et indicateurs.

## Direction contract

THESIS : le solde réel écrit à la craie comme le prix du jour sur l'ardoise du primeur ; refuse le tableau de bord à trois cartes chiffrées du budget standard.

OWN-WORLD : rail ardoise vert-noir (#24302a) à gauche, craie blanche (#f1f0e8) pour le texte du rail, craie jaune (#f2c94c) réservée uniquement à l'argent pas encore débité, partout (reste à débiter, soulignement des montants non débités, série « à débiter » des graphiques) ; zone de travail gris clair froid (#f3f4f0), rangées blanches à filet fin ; chaque catégorie a sa couleur de craie pâle fixe, de la pastille aux graphiques ; chiffres à la main (Kalam 700) uniquement pour les grands montants du rail ; tout le reste en police système ; montants en chiffres tabulaires alignés à droite.

STORY : la personne saisit le solde affiché par sa banque, dépose ses photos (ou les envoie par QR code), vérifie ce que Gemini a lu, coche « Débité » ticket par ticket en suivant son téléphone, et lit son solde réel à gauche ; elle retrouve un ticket dans l'Historique et voit où part l'argent dans Indicateurs.

FIRST VIEWPORT : rail ardoise 320px : nom, « Solde réel » en très grand à la craie, banque et reste à débiter (jaune) en craie moyenne, navigation des quatre écrans en bas. Zone principale : titre « À pointer », champ « Solde affiché par la banque », boutons « Ajouter des tickets » (principal) et « Depuis le téléphone » ; zone de dépôt ; liste des tickets non débités en rangées (vignette photo, magasin + date, catégorie, montant souligné jaune, case Débité, badge « À vérifier »). Action principale : cocher Débité.

FORM : direction assignée, position 5 de ma liste ordonnée ; seed:1c7591299b39a93d. Mouvement signature : quand un ticket est coché, son montant est barré d'un trait de craie et le solde réel du rail se réécrit ; le ticket suivant reçoit le focus (Espace pour cocher, flèches pour avancer).

FINISH : unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
