import { useEffect, useRef, useState } from 'react'
import { api, couleurCategorie, dateCourte, euros, eurosSaisie, lireEuros } from './api.js'
import Icone from './icones.jsx'

/**
 * Une rangée de ticket : vignette, champs modifiables, cases Espèces et Débité.
 * Espace coche « Débité », flèches haut/bas passent au ticket voisin.
 */
export default function Ticket({ ticket, categories, ouvrir, onChange, onRetire, onErreur }) {
  const [ouvert, setOuvert] = useState(ouvrir || ticket.statut === 'a_verifier')
  const pointe = ticket.credit ? 'crédité' : 'débité' // un crédit se coche quand il arrive sur le compte
  const [barre, setBarre] = useState(false)
  const [coche, setCoche] = useState(null) // affichage immédiat, avant la réponse du serveur
  const debite = coche ?? ticket.debite
  const lecture = ticket.statut === 'lecture'

  async function modifier(champs) {
    try {
      onChange(await api(`/api/tickets/${ticket.id}`, { methode: 'PATCH', json: champs }))
      return true
    } catch (e) {
      onErreur(e.message)
      return false
    }
  }

  async function basculerDebite() {
    if (lecture || ticket.especes) return
    setCoche(!ticket.debite)
    if (!ticket.debite && onRetire) {
      setBarre(true) // trait de craie, puis le ticket quitte la liste
      await new Promise((r) => setTimeout(r, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 420))
    }
    const ok = await modifier({ debite: !ticket.debite })
    setCoche(null); setBarre(false)
    if (ok && !ticket.debite && onRetire) onRetire(ticket.id)
  }

  function clavier(e) {
    if (e.target !== e.currentTarget) return
    if (e.key === ' ') { e.preventDefault(); basculerDebite() }
    if (e.key === 'ArrowDown') { e.preventDefault(); e.currentTarget.nextElementSibling?.focus() }
    if (e.key === 'ArrowUp') { e.preventDefault(); e.currentTarget.previousElementSibling?.focus() }
    if (e.key === 'Enter') setOuvert((o) => !o)
  }

  return (
    <li className={`ticket ${ticket.debite ? 'est-debite' : ''} ${lecture ? 'en-lecture' : ''}`} tabIndex={0} onKeyDown={clavier}
      aria-label={`${ticket.magasin || (ticket.credit ? 'Crédit' : 'Ticket')}, ${ticket.credit ? 'plus ' : ''}${euros(ticket.montant_cents)}, ${ticket.debite ? pointe : `pas encore ${pointe}`}`}>
      <Vignette ticket={ticket} />
      <div className="ticket-qui">
        <span className="ticket-magasin">{lecture ? 'Lecture du ticket…' : ticket.magasin || (ticket.credit ? 'Remboursement à compléter' : 'Magasin à compléter')}</span>
        <span className="ticket-date">
          {lecture ? 'Gemini lit la photo' : dateCourte(ticket.date)}
          {ticket.credit && <span className="badge credit">Crédit</span>}
          {ticket.auto && <span className="badge auto" title="Ajoutée par une ligne automatique (Réglages)">Auto</span>}
          {ticket.statut === 'a_verifier' && <span className="badge">À vérifier</span>}
        </span>
      </div>
      <span className="pastille" style={{ '--cat': couleurCategorie(categories, ticket.categorie) }}>{ticket.categorie}</span>
      <span className={`montant ${barre ? 'barre' : ''} ${ticket.credit ? 'credit' : !ticket.debite && !ticket.especes ? 'a-debiter' : ''}`}>
        {ticket.credit ? `+ ${euros(ticket.montant_cents)}` : euros(ticket.montant_cents)}
      </span>
      {ticket.especes ? (
        <span className="especes">Espèces<br />rien à débiter</span>
      ) : (
        <label className="case debite">
          <input type="checkbox" checked={debite} disabled={lecture} onChange={basculerDebite} />
          {ticket.credit ? 'Crédité' : 'Débité'}
        </label>
      )}
      <button type="button" className="bouton-icone" onClick={() => setOuvert((o) => !o)} aria-expanded={ouvert}
        aria-label={ticket.credit ? 'Modifier le crédit' : 'Modifier le ticket'} disabled={lecture}>
        <Icone nom="stylo" />
      </button>
      {ouvert && !lecture && <Edition ticket={ticket} categories={categories} modifier={modifier} onFermer={() => setOuvert(false)}
        onSupprime={onRetire} onErreur={onErreur} onChange={onChange} />}
    </li>
  )
}

function Vignette({ ticket }) {
  const dialogue = useRef(null)
  if (!ticket.photo_url) return <span className="vignette vide" aria-hidden="true"><Icone nom="stylo" /></span>
  return (
    <>
      <button type="button" className="vignette" onClick={() => dialogue.current.showModal()} aria-label="Voir la photo en grand">
        <img src={ticket.photo_url} alt="" loading="lazy" />
      </button>
      <dialog ref={dialogue} className="visionneuse" onClick={(e) => e.target === dialogue.current && dialogue.current.close()}>
        <img src={ticket.photo_url} alt={`Ticket ${ticket.magasin}`} />
        <button type="button" className="bouton-icone fermer" onClick={() => dialogue.current.close()} aria-label="Fermer">
          <Icone nom="fermer" />
        </button>
      </dialog>
    </>
  )
}

function Edition({ ticket, categories, modifier, onFermer, onSupprime, onErreur, onChange }) {
  const [montant, setMontant] = useState(eurosSaisie(ticket.montant_cents))
  const premier = useRef(null)
  useEffect(() => { if (ticket.statut === 'a_verifier' && !ticket.magasin) premier.current?.focus() }, []) // eslint-disable-line react-hooks/exhaustive-deps

  function enregistrerMontant() {
    const cents = lireEuros(montant)
    if (cents == null) return onErreur('Montant illisible : écrivez par exemple 12,50.')
    if (cents !== ticket.montant_cents) modifier({ montant_cents: cents })
  }

  async function supprimer() {
    if (!window.confirm(`Supprimer ce ticket${ticket.magasin ? ` (${ticket.magasin})` : ''} et sa photo ?`)) return
    try {
      await api(`/api/tickets/${ticket.id}`, { methode: 'DELETE' })
      onSupprime ? onSupprime(ticket.id) : onChange(null, ticket.id)
    } catch (e) {
      onErreur(e.message)
    }
  }

  async function relire() {
    try { onChange(await api(`/api/tickets/${ticket.id}/relire`, { methode: 'POST' })) } catch (e) { onErreur(e.message) }
  }

  return (
    <div className="edition">
      {ticket.note && <p className="note">{ticket.note}</p>}
      <div className="champs">
        <label>{ticket.credit ? 'Nom (magasin, organisme…)' : 'Magasin'}<input ref={premier} defaultValue={ticket.magasin} onBlur={(e) => e.target.value !== ticket.magasin && modifier({ magasin: e.target.value.trim() })} /></label>
        <label>Date<input type="date" defaultValue={ticket.date ?? ''} onChange={(e) => e.target.value && modifier({ date: e.target.value })} /></label>
        <label>Montant (€)<input inputMode="decimal" value={montant} onChange={(e) => setMontant(e.target.value)} onBlur={enregistrerMontant} /></label>
        <label>Catégorie
          <select value={ticket.categorie} onChange={(e) => modifier({ categorie: e.target.value })}>
            {categories.map((c) => <option key={c.nom}>{c.nom}</option>)}
          </select>
        </label>
        {!ticket.credit && <label className="case"><input type="checkbox" checked={ticket.especes} onChange={(e) => modifier({ especes: e.target.checked })} /> Payé en espèces</label>}
      </div>
      <div className="actions">
        {ticket.statut === 'a_verifier' && <button type="button" className="bouton principal" onClick={() => { modifier({ statut: 'ok' }); onFermer() }}><Icone nom="valider" /> C'est juste</button>}
        {ticket.photo_url && <button type="button" className="bouton" onClick={relire}><Icone nom="relire" /> Relire avec Gemini</button>}
        <button type="button" className="bouton danger" onClick={supprimer}><Icone nom="corbeille" /> Supprimer</button>
      </div>
    </div>
  )
}
