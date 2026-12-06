# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Même recette que le projet « App Voix » (choix de l'utilisateur) : serveur Python local FastAPI sur 127.0.0.1, interface React + Vite construite en fichiers statiques, affichée dans une fenêtre pywebview, empaquetée en application macOS (.dmg) par PyInstaller sur GitHub Actions. SQLite et photos dans `Documents/TicketsCourses/`. Gestionnaire de paquets front : pnpm.

## Users

Une seule personne, sur son Mac, à l'aise avec l'ordinateur. Après ses courses (ou quand elle fait sa « compta »), elle ajoute les photos de ses tickets de caisse, ouvre l'appli de sa banque sur son téléphone et pointe ticket par ticket ce qui a déjà été débité.

## Product Purpose

Donner le **solde réel** : le solde affiché par la banque moins les tickets pas encore débités. Exemple de référence : la banque affiche 500 €, 300 € de tickets ne sont pas encore passés, le solde réel est de 200 €. En plus : un historique de tous les tickets (photo comprise) pour retrouver un achat, et des indicateurs de dépenses.

## Positioning

Pas une appli de budget connectée à la banque : tout reste sur l'ordinateur, sans compte ni cloud. La matière première est la photo du ticket ; Gemini (clé gratuite) la lit, la personne corrige si besoin et coche.

## Operating Context

- Le pointage se fait avec le téléphone (appli bancaire) dans une main et le Mac devant soi : la liste des tickets non débités doit se parcourir et se cocher vite.
- Les photos arrivent par glisser-déposer sur le Mac, ou depuis le téléphone via un QR code (même Wi-Fi, appli ouverte sur le Mac).
- La lecture Gemini prend quelques secondes par ticket ; sans clé, sans internet ou quota épuisé, la saisie est manuelle.

## Capabilities and Constraints

- Écrans : À pointer, Historique, Indicateurs, Réglages.
- Ticket : magasin, date, montant total, catégorie (Alimentation, Maison, Hygiène & santé, Carburant & transport, Vêtements, Loisirs, Autre), case « débité », case « payé en espèces » (exclu du reste à débiter, compté dans les dépenses), statut de lecture (lecture / à vérifier / ok).
- Chaque solde saisi est daté et gardé (évolution du solde réel).
- Indicateurs : mois comparé au précédent, répartition par catégorie, top magasins, 12 derniers mois, panier moyen et nombre de tickets, évolution du solde réel.
- Sauvegarde / restauration ZIP (la clé Gemini n'y est pas).
- Hors périmètre : comptes, cloud, détail des articles, plusieurs utilisateurs, import de relevés bancaires.

## Brand Commitments

Nom affiché : « Tickets de courses ». Interface en français, montants en euros au format français (1 234,56 €).

## Evidence on Hand

Aucune donnée réelle ; les démonstrations utilisent des tickets fictifs.

## Product Principles

1. Le solde réel est la réponse ; tout le reste sert à y arriver juste.
2. Pointer doit aller aussi vite que lire son relevé : un coup d'œil, un clic.
3. Ce que l'IA a lu est une proposition, visiblement « à vérifier » jusqu'à correction ou validation.
4. Rien ne quitte l'ordinateur, sauf la photo envoyée à Gemini.
