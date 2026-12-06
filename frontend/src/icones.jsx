// Icônes dessinées au trait (24 px, trait 1,75), une seule famille pour toute l'appli.
const chemins = {
  photo: 'M4 8h3l1.5-2h7L17 8h3v11H4z M12 17a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z',
  telephone: 'M8 3h8a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z M11 18h2',
  stylo: 'M4 20l1-4L16 5l3 3L8 19z M14 7l3 3',
  corbeille: 'M5 7h14 M9 7V4h6v3 M7 7l1 13h8l1-13',
  relire: 'M20 12a8 8 0 1 1-2.3-5.7 M20 4v5h-5',
  valider: 'M5 12.5l4.5 4.5L19 7',
  fermer: 'M6 6l12 12 M18 6L6 18',
  ardoise: 'M4 5h16v12H4z M8 21l4-4 4 4',
  liste: 'M8 6h12 M8 12h12 M8 18h12 M4 6h.01 M4 12h.01 M4 18h.01',
  historique: 'M12 7v5l3 2 M4 12a8 8 0 1 0 2.3-5.7 M4 4v4h4',
  graphique: 'M4 20V4 M4 20h16 M8 16v-5 M12 16V8 M16 16v-8',
  reglages: 'M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M19 12a7 7 0 0 0-.1-1.2l2-1.5-2-3.4-2.3.9a7 7 0 0 0-2-1.2L14.2 3h-4.4l-.4 2.6a7 7 0 0 0-2 1.2l-2.3-.9-2 3.4 2 1.5a7 7 0 0 0 0 2.4l-2 1.5 2 3.4 2.3-.9a7 7 0 0 0 2 1.2l.4 2.6h4.4l.4-2.6a7 7 0 0 0 2-1.2l2.3.9 2-3.4-2-1.5c.1-.4.1-.8.1-1.2z',
  precedent: 'M15 6l-6 6 6 6',
  suivant: 'M9 6l6 6-6 6',
  sauvegarde: 'M12 4v11 M7 10l5 5 5-5 M5 20h14',
  restaurer: 'M12 20V9 M7 14l5-5 5 5 M5 4h14',
  plus: 'M12 5v14 M5 12h14',
}

export default function Icone({ nom, taille = 18 }) {
  return (
    <svg className="icone" width={taille} height={taille} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={chemins[nom]} />
    </svg>
  )
}
