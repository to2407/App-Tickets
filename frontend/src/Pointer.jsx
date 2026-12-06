import { useCallback, useEffect, useRef, useState } from 'react'
import { api, aujourdhuiIso, couleurCategorie, euros, lireEuros, useCharge } from './api.js'
import Icone from './icones.jsx'
import Ticket from './Ticket.jsx'

export default function Pointer({ resume, rechargerResume, categories }) {
  const [nouveau, setNouveau] = useState(null) // ligne saisie à la main, ouverte pour être remplie
  const [nonDebites, recharger, erreurChargement] = useCharge('/api/tickets?debite=false')
  // Un ticket payé en espèces ne sera jamais débité : il quitte la liste une fois vérifié.
  const tickets = nonDebites?.filter((t) => !(t.especes && t.statut === 'ok'))
  const [erreur, setErreur] = useState(null)
  const [envoi, setEnvoi] = useState(false)
  const [survol, setSurvol] = useState(false)
  const choixFichiers = useRef(null)
  const liste = useRef(null)

  const enLecture = tickets?.some((t) => t.statut === 'lecture')
  useEffect(() => {
    if (!enLecture) return
    const minuteur = setInterval(() => { recharger(); rechargerResume() }, 2000) // suit la lecture Gemini en arrière-plan
    return () => clearInterval(minuteur)
  }, [enLecture, recharger, rechargerResume])

  const toutRecharger = useCallback(() => { recharger(); rechargerResume() }, [recharger, rechargerResume])

  async function envoyer(fichiers) {
    if (!fichiers.length) return
    setEnvoi(true); setErreur(null)
    const corps = new FormData()
    for (const f of fichiers) corps.append('photos', f)
    try { await api('/api/tickets/photos', { methode: 'POST', corps }) } catch (e) { setErreur(e.message) }
    setEnvoi(false); toutRecharger()
  }

  // Saisie à la main (ticket sans photo, ou crédit) : la ligne s'ouvre directement pour être remplie.
  async function saisir(credit) {
    try {
      const t = await api('/api/tickets', { methode: 'POST', json: { date: aujourdhuiIso(), credit } })
      setNouveau(t.id)
    } catch (e) { setErreur(e.message) }
    toutRecharger()
  }

  function retirer(id) {
    // Le focus passe au ticket suivant : on enchaîne le pointage au clavier.
    const rangées = [...(liste.current?.children ?? [])]
    const i = tickets.findIndex((t) => t.id === id)
    ;(rangées[i + 1] ?? rangées[i - 1])?.focus()
    toutRecharger()
  }

  const total = tickets?.length ?? 0
  const credits = tickets?.filter((t) => t.credit).length ?? 0
  const s = (n) => (n > 1 ? 's' : '')
  const debits = total - credits
  const restants = [debits && `${debits} ticket${s(debits)} pas encore débité${s(debits)}`,
    credits && `${credits} crédit${s(credits)} pas encore crédité${s(credits)}`].filter(Boolean).join(' et ')
  return (
    <section className="ecran">
      <header className="entete">
        <h1>À pointer</h1>
        <SoldeBanque resume={resume} onSaisi={rechargerResume} onErreur={setErreur} />
      </header>

      <div className={`depot ${survol ? 'survol' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setSurvol(true) }} onDragLeave={() => setSurvol(false)}
        onDrop={(e) => { e.preventDefault(); setSurvol(false); envoyer([...e.dataTransfer.files]) }}>
        <p>{envoi ? 'Envoi des photos…' : 'Glissez ici les photos de vos tickets'}</p>
        <div className="actions">
          <button type="button" className="bouton principal" onClick={() => choixFichiers.current.click()} disabled={envoi}>
            <Icone nom="photo" /> Ajouter des photos
          </button>
          <Telephone onErreur={setErreur} onRafraichir={toutRecharger} />
          <button type="button" className="bouton" onClick={() => saisir(false)}><Icone nom="stylo" /> Saisir sans photo</button>
          <button type="button" className="bouton" onClick={() => saisir(true)}><Icone nom="plus" /> Ajouter un crédit</button>
        </div>
        <input ref={choixFichiers} type="file" accept="image/*,.heic,.heif" multiple hidden
          onChange={(e) => { envoyer([...e.target.files]); e.target.value = '' }} />
      </div>

      {(erreur || erreurChargement) && <p className="erreur" role="alert">{erreur || erreurChargement}<button type="button" className="bouton-icone" onClick={() => setErreur(null)} aria-label="Fermer le message"><Icone nom="fermer" taille={16} /></button></p>}

      <AVenir lignes={resume?.a_venir} categories={categories} />

      {tickets && (total === 0 ? (
        <div className="vide">
          <p className="vide-titre">Rien à pointer.</p>
          <p>Tous vos tickets sont débités. Ajoutez les photos de vos prochaines courses quand vous les avez.</p>
        </div>
      ) : (
        <>
          <p className="consigne">{restants}. Cochez « Débité » ou « Crédité » quand la ligne apparaît sur votre compte (Espace pour cocher, flèches pour passer à la suivante).</p>
          <ul className="tickets" ref={liste}>
            {tickets.map((t) => <Ticket key={t.id} ticket={t} categories={categories} ouvrir={t.id === nouveau} onChange={toutRecharger} onRetire={retirer} onErreur={setErreur} />)}
          </ul>
        </>
      ))}
    </section>
  )
}

function SoldeBanque({ resume, onSaisi, onErreur }) {
  const [valeur, setValeur] = useState('')
  async function enregistrer(e) {
    e.preventDefault()
    const cents = lireEuros(valeur)
    if (cents == null) return onErreur('Solde illisible : écrivez par exemple 508,15.')
    try { await api('/api/soldes', { methode: 'POST', json: { montant_cents: cents } }); setValeur(''); onSaisi() } catch (err) { onErreur(err.message) }
  }
  return (
    <form className="solde" onSubmit={enregistrer}>
      <label htmlFor="solde-banque">Solde affiché par la banque aujourd'hui</label>
      <div className="solde-ligne">
        <input id="solde-banque" inputMode="decimal"
          value={valeur} onChange={(e) => setValeur(e.target.value)} />
        <span className="unite">€</span>
        <button type="submit" className="bouton" disabled={!valeur.trim()}>Enregistrer</button>
      </div>
      {resume?.solde_banque_cents != null && (
        <span className="dernier">Dernier solde saisi : {euros(resume.solde_banque_cents)} · {new Date(resume.solde_saisi_le.replace(' ', 'T')).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' })}</span>
      )}
    </form>
  )
}

function Telephone({ onErreur, onRafraichir }) {
  const dialogue = useRef(null)
  const [lien, setLien] = useState(null)
  const [ouvert, setOuvert] = useState(false)
  useEffect(() => {
    if (!ouvert) return
    const minuteur = setInterval(onRafraichir, 3000) // les photos du téléphone apparaissent pendant l'envoi
    return () => clearInterval(minuteur)
  }, [ouvert, onRafraichir])
  async function ouvrir() {
    try {
      setLien(await api('/api/telephone', { methode: 'POST' }))
      dialogue.current.showModal()
      setOuvert(true)
    } catch (e) { onErreur(e.message) }
  }
  return (
    <>
      <button type="button" className="bouton" onClick={ouvrir}><Icone nom="telephone" /> Depuis le téléphone</button>
      <dialog ref={dialogue} className="panneau panneau-qr" onClose={() => { setOuvert(false); onRafraichir() }}>
        <h2>Envoyer depuis le téléphone</h2>
        {lien && <div className="qr" dangerouslySetInnerHTML={{ __html: lien.qr_svg }} />}
        <ol>
          <li>Le téléphone doit être sur le <strong>même Wi-Fi</strong> que cet ordinateur.</li>
          <li>Visez ce code avec l'appareil photo du téléphone, puis ouvrez le lien.</li>
          <li>Prenez vos tickets en photo : ils arrivent ici tout seuls.</li>
        </ol>
        <p className="petit">Le lien ne marche que tant que l'application est ouverte sur cet ordinateur.</p>
        <button type="button" className="bouton principal" onClick={() => dialogue.current.close()}>J'ai fini</button>
      </dialog>
    </>
  )
}

/** Lignes automatiques encore à venir ce mois-ci : pas encore des tickets, elles ne se cochent pas. */
function AVenir({ lignes, categories }) {
  if (!lignes?.length) return null
  return (
    <section className="a-venir" aria-labelledby="a-venir-titre">
      <div className="a-venir-entete">
        <h2 id="a-venir-titre">À venir ce mois-ci</h2>
        <a href="#/reglages" className="lien">Modifier dans Réglages</a>
      </div>
      <ul className="tickets">
        {lignes.map((l) => {
          const date = new Date(`${l.prochaine}T12:00:00`)
          return (
            <li key={l.id} className="ticket prevu">
              <span className="jour-prevu" aria-hidden="true">
                <strong>{date.getDate()}</strong>{date.toLocaleDateString('fr-FR', { month: 'short' }).replace('.', '')}
              </span>
              <div className="ticket-qui">
                <span className="ticket-magasin">{l.nom}</span>
                <span className="ticket-date">Arrive le {date.toLocaleDateString('fr-FR', { day: 'numeric', month: 'long' })}<span className="badge auto">Auto</span></span>
              </div>
              <span className="pastille" style={{ '--cat': couleurCategorie(categories, l.categorie) }}>{l.categorie}</span>
              <span className={`montant ${l.credit ? 'credit' : ''}`}>{l.credit ? `+ ${euros(l.montant_cents)}` : euros(l.montant_cents)}</span>
              <span className="petit">À venir</span>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
