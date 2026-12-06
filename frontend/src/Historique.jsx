import { useState } from 'react'
import { euros, useCharge } from './api.js'
import Ticket from './Ticket.jsx'

export default function Historique({ rechargerResume, categories }) {
  const [filtres, setFiltres] = useState({ q: '', du: '', au: '', categorie: '', debite: '' })
  const params = new URLSearchParams(Object.entries(filtres).filter(([, v]) => v !== ''))
  const [tickets, recharger, erreurChargement] = useCharge(`/api/tickets?${params}`)
  const [erreur, setErreur] = useState(null)
  const changer = (champ) => (e) => setFiltres((f) => ({ ...f, [champ]: e.target.value }))
  const filtre = Object.values(filtres).some(Boolean)
  const total = tickets?.reduce((s, t) => s + (t.credit ? -t.montant_cents : t.montant_cents), 0) ?? 0 // un crédit retranche

  return (
    <section className="ecran">
      <header className="entete"><h1>Historique</h1></header>
      <form className="filtres" role="search" onSubmit={(e) => e.preventDefault()}>
        <label className="large">Magasin<input type="search" placeholder="Lidl, Carrefour…" value={filtres.q} onChange={changer('q')} /></label>
        <label>Du<input type="date" value={filtres.du} onChange={changer('du')} /></label>
        <label>Au<input type="date" value={filtres.au} onChange={changer('au')} /></label>
        <label>Catégorie
          <select value={filtres.categorie} onChange={changer('categorie')}>
            <option value="">Toutes</option>
            {categories.map((c) => <option key={c.nom}>{c.nom}</option>)}
          </select>
        </label>
        <label>État
          <select value={filtres.debite} onChange={changer('debite')}>
            <option value="">Tous</option><option value="true">Débités</option><option value="false">Pas encore débités</option>
          </select>
        </label>
        {filtre && <button type="button" className="bouton" onClick={() => setFiltres({ q: '', du: '', au: '', categorie: '', debite: '' })}>Effacer</button>}
      </form>

      {(erreur || erreurChargement) && <p className="erreur" role="alert">{erreur || erreurChargement}</p>}
      {tickets && (tickets.length === 0 ? (
        <div className="vide">
          <p className="vide-titre">{filtre ? 'Aucun ticket ne correspond.' : 'Aucun ticket pour l’instant.'}</p>
          <p>{filtre ? 'Élargissez la période ou effacez les filtres.' : 'Les tickets ajoutés dans « À pointer » apparaissent ici, débités ou non.'}</p>
        </div>
      ) : (
        <>
          <p className="consigne">{tickets.length} ligne{tickets.length > 1 ? 's' : ''} · {total < 0 ? `+ ${euros(-total)} (plus de crédits que de dépenses)` : euros(total)}</p>
          <ul className="tickets">
            {tickets.map((t) => <Ticket key={t.id} ticket={t} categories={categories} onErreur={setErreur} onChange={() => { recharger(); rechargerResume() }} />)}
          </ul>
        </>
      ))}
    </section>
  )
}
