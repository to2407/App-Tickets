import { useRef, useState } from 'react'
import { api, useCharge } from './api.js'
import Icone from './icones.jsx'

export default function Reglages({ rechargerResume }) {
  const [reglages, recharger] = useCharge('/api/reglages')
  const [cle, setCle] = useState('')
  const [message, setMessage] = useState(null)
  const fichier = useRef(null)

  async function enregistrer(e) {
    e.preventDefault()
    const champs = Object.fromEntries(new FormData(e.target))
    if (!champs.gemini_cle) delete champs.gemini_cle // champ vide : on garde la clé déjà enregistrée
    try { await api('/api/reglages', { methode: 'PUT', json: champs }); setCle(''); recharger(); setMessage({ ok: true, texte: 'Réglages enregistrés.' }) } catch (err) { setMessage({ texte: err.message }) }
  }

  async function restaurer(e) {
    const f = e.target.files[0]
    e.target.value = ''
    if (!f || !window.confirm(`Remplacer tous les tickets actuels par ceux de « ${f.name} » ?\nUne copie de l'état actuel sera gardée dans le dossier TicketsCourses/sauvegardes.`)) return
    const corps = new FormData(); corps.append('fichier', f)
    try { await api('/api/restauration', { methode: 'POST', corps }); rechargerResume(); setMessage({ ok: true, texte: 'Sauvegarde restaurée.' }) } catch (err) { setMessage({ texte: err.message }) }
  }

  return (
    <section className="ecran etroit">
      <header className="entete"><h1>Réglages</h1></header>
      {message && <p className={message.ok ? 'succes' : 'erreur'} role="status">{message.texte}</p>}

      <form className="bloc" onSubmit={enregistrer}>
        <h2>Lecture des tickets par Gemini</h2>
        <p>Gemini lit le magasin, la date et le montant sur la photo. Il faut une clé gratuite : ouvrez <a href="https://aistudio.google.com/apikey" target="_blank" rel="noreferrer">Google AI Studio</a>, connectez-vous avec un compte Google, cliquez sur « Create API key » et collez la clé ici.</p>
        <p className="petit">La photo du ticket est envoyée à Google pour être lue ; avec une clé gratuite, Google peut s'en servir pour améliorer ses services. Tout le reste reste sur ce Mac.</p>
        <label>Clé Gemini
          <input name="gemini_cle" type="password" autoComplete="off" value={cle} onChange={(e) => setCle(e.target.value)}
            placeholder={reglages?.gemini_cle_definie ? 'Clé enregistrée (laisser vide pour la garder)' : 'Collez la clé ici'} />
        </label>
        <label>Modèle<input name="gemini_modele" defaultValue={reglages?.gemini_modele} key={reglages?.gemini_modele} /></label>
        <p className="petit">À changer seulement si Gemini répond « modèle introuvable ».</p>
        <button type="submit" className="bouton principal"><Icone nom="valider" /> Enregistrer</button>
      </form>

      <div className="bloc">
        <h2>Sauvegarde</h2>
        <p>Les tickets et leurs photos sont rangés dans le dossier <strong>Documents/TicketsCourses</strong> de ce Mac. Pensez à garder une copie ailleurs (clé USB, Drive…).</p>
        <div className="actions">
          <a className="bouton principal" href="/api/sauvegarde" download><Icone nom="sauvegarde" /> Télécharger une sauvegarde</a>
          <button type="button" className="bouton" onClick={() => fichier.current.click()}><Icone nom="restaurer" /> Restaurer une sauvegarde…</button>
          <input ref={fichier} type="file" accept=".zip" hidden onChange={restaurer} />
        </div>
      </div>
    </section>
  )
}
