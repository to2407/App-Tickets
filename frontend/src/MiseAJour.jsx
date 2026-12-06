import { useEffect, useRef, useState } from 'react'
import { api, useCharge } from './api.js'
import Icone from './icones.jsx'

/**
 * « Rechercher une mise à jour » : la seule connexion de l'appli à GitHub, uniquement sur ce clic.
 * La nouvelle version remplace l'application puis la relance ; les tickets ne sont pas touchés.
 */
export default function MiseAJour({ onFermer }) {
  const dialogue = useRef(null)
  const [info, , erreurRecherche] = useCharge('/api/mise-a-jour')
  const [sauvegarder, setSauvegarder] = useState(true)
  const [etat, setEtat] = useState('choix') // choix | installation | relance
  const [erreur, setErreur] = useState(null)
  useEffect(() => { dialogue.current.showModal() }, [])

  async function installer() {
    setEtat('installation'); setErreur(null)
    try {
      await api('/api/mise-a-jour/installer', { methode: 'POST', json: { sauvegarder } })
      setEtat('relance')
    } catch (e) { setErreur(e.message); setEtat('choix') }
  }

  const automatique = info?.disponible && info.automatique && info.fichier
  const occupe = etat !== 'choix'
  return (
    <dialog ref={dialogue} className="panneau panneau-maj" onClose={onFermer} onCancel={(e) => occupe && e.preventDefault()}>
      <h2>Mise à jour de l'application</h2>
      {!info && !erreurRecherche && <p role="status">Recherche d'une nouvelle version…</p>}
      {(erreur || erreurRecherche) && <p className="erreur" role="alert">{erreur || erreurRecherche}</p>}
      {info && !info.disponible && <p className="succes" role="status">Vous avez la dernière version ({info.actuelle}).</p>}
      {info?.disponible && etat !== 'relance' && (
        <>
          <p><strong>Version {info.derniere} disponible</strong> <span className="petit">(vous avez la {info.actuelle})</span></p>
          {automatique ? (
            <>
              <p className="petit">L'application télécharge la nouvelle version (une à deux minutes), se ferme, se remplace puis se rouvre toute seule. Vos tickets et leurs photos ne sont pas touchés.</p>
              <label className="case"><input type="checkbox" checked={sauvegarder} disabled={occupe} onChange={(e) => setSauvegarder(e.target.checked)} />
                Sauvegarder mes tickets avant (dossier TicketsCourses/sauvegardes)</label>
            </>
          ) : (
            <p className="petit">Téléchargez-la depuis <a href={info.page} target="_blank" rel="noreferrer">la page des versions</a>, ouvrez le fichier .dmg et glissez l'application dans Applications.</p>
          )}
          {etat === 'installation' && <p className="note" role="status">Téléchargement et préparation… ne fermez pas l'application.</p>}
        </>
      )}
      {etat === 'relance' && <p className="note" role="status">L'application va se fermer puis se rouvrir toute seule en version {info.derniere}, dans quelques secondes. Ne la relancez pas vous-même.</p>}
      <div className="actions">
        {automatique && etat === 'choix' ? (
          <>
            <button type="button" className="bouton" onClick={() => dialogue.current.close()}>Plus tard</button>
            <button type="button" className="bouton principal" onClick={installer}><Icone nom="sauvegarde" /> Mettre à jour maintenant</button>
          </>
        ) : (
          <button type="button" className="bouton" disabled={occupe} onClick={() => dialogue.current.close()}>Fermer</button>
        )}
      </div>
    </dialog>
  )
}
