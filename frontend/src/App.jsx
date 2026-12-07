import { useEffect, useState } from 'react'
import { euros, lireEuros, useCharge } from './api.js'
import Icone from './icones.jsx'
import Pointer from './Pointer.jsx'
import Historique from './Historique.jsx'
import Indicateurs from './Indicateurs.jsx'
import Reglages from './Reglages.jsx'
import MiseAJour from './MiseAJour.jsx'

const ECRANS = [
  { id: 'pointer', titre: 'À pointer', icone: 'liste', Composant: Pointer },
  { id: 'historique', titre: 'Historique', icone: 'historique', Composant: Historique },
  { id: 'indicateurs', titre: 'Indicateurs', icone: 'graphique', Composant: Indicateurs },
  { id: 'reglages', titre: 'Réglages', icone: 'reglages', Composant: Reglages },
]
const ecranDuHash = () => ECRANS.find((e) => `#/${e.id}` === window.location.hash) ?? ECRANS[0]

export default function App() {
  const [ecran, setEcran] = useState(ecranDuHash)
  const [resume, rechargerResume] = useCharge('/api/resume')
  const [categories, rechargerCategories] = useCharge('/api/categories')
  const [miseAJour, setMiseAJour] = useState(false)

  useEffect(() => {
    const suivre = () => setEcran(ecranDuHash())
    window.addEventListener('hashchange', suivre)
    return () => window.removeEventListener('hashchange', suivre)
  }, [])

  const { Composant } = ecran
  return (
    <div className="appli">
      <aside className="ardoise">
        <div className="marque"><Icone nom="ardoise" /> Tickets de courses</div>
        <Ardoise resume={resume} />
        {resume?.solde_banque_cents != null && <VerifierSolde resume={resume} />}
        <nav aria-label="Écrans">
          {ECRANS.map((e) => (
            <a key={e.id} href={`#/${e.id}`} aria-current={e.id === ecran.id ? 'page' : undefined}>
              <Icone nom={e.icone} /> {e.titre}
            </a>
          ))}
        </nav>
        {resume && (
          <p className="version">
            Version {resume.version} · <button type="button" className="lien" onClick={() => setMiseAJour(true)}>Rechercher une mise à jour</button>
          </p>
        )}
      </aside>
      <main className="travail">
        <Composant resume={resume} rechargerResume={rechargerResume} categories={categories ?? []} rechargerCategories={rechargerCategories} />
      </main>
      {miseAJour && <MiseAJour onFermer={() => setMiseAJour(false)} />}
    </div>
  )
}

function Ardoise({ resume }) {
  if (!resume) return <div className="ardoise-chiffres" />
  const connu = resume.solde_reel_cents != null
  const texteSolde = connu ? euros(resume.solde_reel_cents) : '— €'
  return (
    <div className="ardoise-chiffres" aria-live="polite">
      <div>
        <div className="craie-legende">Solde réel</div>
        {/* key : la craie se réécrit quand le montant change */}
        <div key={resume.solde_reel_cents} className={`craie-solde ${resume.solde_reel_cents < 0 ? 'negatif' : ''}`}
          style={{ fontSize: `min(64px, ${texteSolde.length > 10 ? 16 : texteSolde.length > 8 ? 19 : 24}cqi)` }}>
          {texteSolde}
        </div>
        {!connu && <p className="craie-aide">Saisissez le solde affiché par votre banque pour le calculer.</p>}
      </div>
      {resume.prevu_fin_mois_cents != null && (
        <div>
          {/* solde réel + lignes automatiques encore à venir ce mois-ci */}
          <div className="craie-legende">Prévu au {new Date(`${resume.fin_mois}T12:00:00`).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' })}</div>
          <div className={`craie-moyen ${resume.prevu_fin_mois_cents < 0 ? 'negatif' : ''}`}>{euros(resume.prevu_fin_mois_cents)}</div>
        </div>
      )}
      <div>
        <div className="craie-legende">Banque{resume.solde_saisi_le && ` · saisi le ${new Date(resume.solde_saisi_le.replace(' ', 'T')).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' })}`}</div>
        <div className="craie-moyen">{euros(resume.solde_banque_cents)}</div>
      </div>
      <div>
        <div className="craie-legende">Reste à débiter</div>
        <div className="craie-moyen a-debiter">{resume.reste_a_debiter_cents ? `− ${euros(resume.reste_a_debiter_cents)}` : euros(0)}</div>
      </div>
      {resume.a_recevoir_cents > 0 && (
        <div>
          <div className="craie-legende">Reste à créditer</div>
          <div className="craie-moyen">+ {euros(resume.a_recevoir_cents)}</div>
        </div>
      )}
    </div>
  )
}

/** Les tickets cochés depuis le dernier solde saisi expliquent-ils le solde de la banque aujourd'hui ? */
function VerifierSolde({ resume }) {
  const [valeur, setValeur] = useState('')
  const attendu = resume.solde_banque_cents + resume.mouvements_depuis_solde_cents
  const banque = lireEuros(valeur)
  const ecart = banque == null ? null : banque - attendu
  const signe = (c) => (c > 0 ? `+ ${euros(c)}` : c < 0 ? `− ${euros(-c)}` : euros(0))
  return (
    <details className="verifier">
      <summary>Vérifier le solde</summary>
      <dl>
        <dt>Dernier solde saisi</dt><dd>{euros(resume.solde_banque_cents)}</dd>
        <dt>Tickets cochés depuis</dt><dd>{signe(resume.mouvements_depuis_solde_cents)}</dd>
        <dt>Banque attendue</dt><dd><b>{euros(attendu)}</b></dd>
      </dl>
      <label>Solde de la banque aujourd'hui
        <input inputMode="decimal" value={valeur} onChange={(e) => setValeur(e.target.value)} placeholder="ex. 508,15" />
      </label>
      {ecart != null && (
        <p className={`verdict ${ecart ? 'ecart' : 'juste'}`} aria-live="polite">
          {ecart ? `Écart : ${signe(ecart)}. Un ticket manque, une case n'est pas cochée, ou la banque a fait une opération inconnue.`
            : 'Écart : 0,00 €. Tout est comptabilisé.'}
        </p>
      )}
    </details>
  )
}
