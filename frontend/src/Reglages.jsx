import { useRef, useState } from 'react'
import { api, COULEURS, couleurCategorie, dateCourte, euros, eurosSaisie, lireEuros, useCharge } from './api.js'
import Icone from './icones.jsx'

export default function Reglages({ rechargerResume, categories, rechargerCategories }) {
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
    try { await api('/api/restauration', { methode: 'POST', corps }); rechargerResume(); rechargerCategories(); setMessage({ ok: true, texte: 'Sauvegarde restaurée.' }) } catch (err) { setMessage({ texte: err.message }) }
  }

  return (
    <section className="ecran etroit">
      <header className="entete"><h1>Réglages</h1></header>
      {message && <p className={message.ok ? 'succes' : 'erreur'} role="status">{message.texte}</p>}

      <form className="bloc" onSubmit={enregistrer}>
        <h2>Lecture des tickets par Gemini</h2>
        <p>Gemini lit le magasin, la date et le montant sur la photo. Il faut une clé gratuite : ouvrez <a href="https://aistudio.google.com/apikey" target="_blank" rel="noreferrer">Google AI Studio</a>, connectez-vous avec un compte Google, cliquez sur « Create API key » et collez la clé ici.</p>
        <p className="petit">La photo du ticket est envoyée à Google pour être lue ; avec une clé gratuite, Google peut s'en servir pour améliorer ses services. Tout le reste reste sur cet ordinateur.</p>
        <label>Clé Gemini
          <input name="gemini_cle" type="password" autoComplete="off" value={cle} onChange={(e) => setCle(e.target.value)}
            placeholder={reglages?.gemini_cle_definie ? 'Clé enregistrée (laisser vide pour la garder)' : 'Collez la clé ici'} />
        </label>
        <label>Modèle<input name="gemini_modele" defaultValue={reglages?.gemini_modele} key={reglages?.gemini_modele} /></label>
        <p className="petit">À changer seulement si Gemini répond « modèle introuvable ».</p>
        <button type="submit" className="bouton principal"><Icone nom="valider" /> Enregistrer</button>
      </form>

      <Rubriques categories={categories} recharger={rechargerCategories} setMessage={setMessage} />
      <LignesAutomatiques categories={categories} rechargerResume={rechargerResume} setMessage={setMessage} />

      <div className="bloc">
        <h2>Sauvegarde</h2>
        <p>Les tickets et leurs photos sont rangés dans le dossier <strong>Documents/TicketsCourses</strong> de cet ordinateur. Pensez à garder une copie ailleurs (clé USB, Drive…).</p>
        <div className="actions">
          <a className="bouton principal" href="/api/sauvegarde" download><Icone nom="sauvegarde" /> Télécharger une sauvegarde</a>
          <button type="button" className="bouton" onClick={() => fichier.current.click()}><Icone nom="restaurer" /> Restaurer une sauvegarde…</button>
          <input ref={fichier} type="file" accept=".zip" hidden onChange={restaurer} />
        </div>
      </div>
    </section>
  )
}

function Rubriques({ categories, recharger, setMessage }) {
  const [nouvelle, setNouvelle] = useState('')
  const [palette, setPalette] = useState(null) // rubrique dont on choisit la couleur

  async function envoyer(chemin, options, texte) {
    let ok = true
    try { await api(chemin, options); setMessage(texte && { ok: true, texte }) } catch (err) { ok = false; setMessage({ texte: err.message }) }
    recharger()
    return ok
  }
  const url = (nom) => `/api/categories/${encodeURIComponent(nom)}`

  async function ajouter(e) {
    e.preventDefault()
    if (!nouvelle.trim()) return
    await envoyer('/api/categories', { methode: 'POST', json: { nom: nouvelle } }, `Rubrique « ${nouvelle.trim()} » ajoutée.`)
    setNouvelle('')
  }

  async function renommer(c, e) {
    const champ = e.target
    const nom = champ.value.trim()
    if (!nom) { champ.value = c.nom; return }
    if (nom !== c.nom && !await envoyer(url(c.nom), { methode: 'PUT', json: { nom } }, `« ${c.nom} » s'appelle maintenant « ${nom} ».`)) {
      champ.value = c.nom // refusé (nom déjà pris…) : on remet l'ancien
    }
  }

  function supprimer(c) {
    const question = c.nb_tickets
      ? `Supprimer la rubrique « ${c.nom} » ?
${c.nb_tickets === 1 ? 'Son ticket passera' : `Ses ${c.nb_tickets} tickets passeront`} dans « Autre ».`
      : `Supprimer la rubrique « ${c.nom} » ?`
    if (window.confirm(question)) envoyer(url(c.nom), { methode: 'DELETE' }, `Rubrique « ${c.nom} » supprimée.`)
  }

  return (
    <div className="bloc">
      <h2>Rubriques</h2>
      <p>Les rubriques classent les tickets et colorent les graphiques. Gemini range chaque nouveau ticket dans l'une d'elles. Pour renommer, modifiez le nom puis cliquez ailleurs.</p>
      <ul className="rubriques">
        {categories.map((c) => {
          const fixe = c.nom === 'Autre'
          return (
            <li key={c.nom} className="rubrique">
              <button type="button" className="teinte" style={{ '--cat': c.couleur }} aria-expanded={palette === c.nom}
                aria-label={`Couleur de « ${c.nom} »`} onClick={() => setPalette(palette === c.nom ? null : c.nom)} />
              {fixe
                ? <span className="rubrique-nom fixe">Autre <span className="petit">· pour ce qui n'entre nulle part ailleurs</span></span>
                : <input className="rubrique-nom" defaultValue={c.nom} key={c.nom} maxLength={40} aria-label={`Nom de la rubrique « ${c.nom} »`}
                    onBlur={(e) => renommer(c, e)} onKeyDown={(e) => e.key === 'Enter' && e.target.blur()} />}
              <span className="petit rubrique-nombre">{c.nb_tickets} ticket{c.nb_tickets > 1 ? 's' : ''}</span>
              {fixe
                ? <span className="bouton-icone-place" />
                : <button type="button" className="bouton-icone" aria-label={`Supprimer « ${c.nom} »`} title="Supprimer" onClick={() => supprimer(c)}><Icone nom="corbeille" /></button>}
              {palette === c.nom && (
                <div className="palette" role="radiogroup" aria-label={`Couleur de « ${c.nom} »`}>
                  {COULEURS.map((k) => (
                    <button key={k.valeur} type="button" role="radio" aria-checked={k.valeur === c.couleur} aria-label={k.nom} title={k.nom}
                      className="teinte" style={{ '--cat': k.valeur }}
                      onClick={() => { setPalette(null); envoyer(url(c.nom), { methode: 'PUT', json: { nom: c.nom, couleur: k.valeur } }) }} />
                  ))}
                </div>
              )}
            </li>
          )
        })}
      </ul>
      <form className="actions" onSubmit={ajouter}>
        <input value={nouvelle} onChange={(e) => setNouvelle(e.target.value)} maxLength={40} placeholder="Nouvelle rubrique (ex. Animaux)" aria-label="Nom de la nouvelle rubrique" />
        <button type="submit" className="bouton" disabled={!nouvelle.trim()}><Icone nom="plus" /> Ajouter</button>
      </form>
    </div>
  )
}

function LignesAutomatiques({ categories, rechargerResume, setMessage }) {
  const [lignes, recharger] = useCharge('/api/recurrentes')
  const [edition, setEdition] = useState(null) // ligne en cours de modification ; null : formulaire d'ajout

  async function envoyer(chemin, options, texte) {
    try { await api(chemin, options); setMessage({ ok: true, texte }); recharger(); rechargerResume(); return true } catch (err) { setMessage({ texte: err.message }); return false }
  }

  async function enregistrer(e) {
    e.preventDefault()
    const f = Object.fromEntries(new FormData(e.target))
    const montant_cents = lireEuros(f.montant)
    if (!montant_cents || montant_cents < 0) return setMessage({ texte: 'Montant illisible : écrivez par exemple 1 800 ou 12,50.' })
    const json = { nom: f.nom, montant_cents, categorie: f.categorie, credit: f.sens === 'credit', jour: Number(f.jour) }
    const ok = edition
      ? await envoyer(`/api/recurrentes/${edition.id}`, { methode: 'PUT', json }, `« ${f.nom.trim()} » modifiée : les prochains mois en tiendront compte.`)
      : await envoyer('/api/recurrentes', { methode: 'POST', json }, `« ${f.nom.trim()} » ajoutée : elle reviendra chaque mois le ${json.jour}.`)
    if (ok) { setEdition(null); if (!edition) e.target.reset() }
  }

  function supprimer(l) {
    if (window.confirm(`Supprimer la ligne automatique « ${l.nom} » ?\nLes lignes déjà ajoutées aux tickets restent.`)) {
      if (edition?.id === l.id) setEdition(null)
      envoyer(`/api/recurrentes/${l.id}`, { methode: 'DELETE' }, `« ${l.nom} » ne reviendra plus.`)
    }
  }

  return (
    <div className="bloc">
      <h2>Lignes automatiques</h2>
      <p>Pour ce qui revient chaque mois : un débit (loyer, abonnement…) ou un crédit (salaire, aide…). Le jour choisi, la ligne s'ajoute toute seule aux tickets, pas encore cochée. Si l'application était fermée ce jour-là, elle s'ajoute à la prochaine ouverture.</p>
      {lignes?.length > 0 && (
        <ul className="rubriques">
          {lignes.map((l) => (
            <li key={l.id} className="recurrente">
              <span className="recurrente-qui">
                <span className="rubrique-nom">{l.nom}</span>
                <span className="petit">le {l.jour} de chaque mois · prochaine le {dateCourte(l.prochaine)}</span>
              </span>
              <span className="pastille" style={{ '--cat': couleurCategorie(categories, l.categorie) }}>{l.categorie}</span>
              <span className={`montant ${l.credit ? 'credit' : ''}`}>{l.credit ? `+ ${euros(l.montant_cents)}` : euros(l.montant_cents)}</span>
              <button type="button" className="bouton-icone" aria-label={`Modifier « ${l.nom} »`} title="Modifier" aria-pressed={edition?.id === l.id}
                onClick={() => setEdition(edition?.id === l.id ? null : l)}><Icone nom="stylo" /></button>
              <button type="button" className="bouton-icone" aria-label={`Supprimer « ${l.nom} »`} title="Supprimer" onClick={() => supprimer(l)}><Icone nom="corbeille" /></button>
            </li>
          ))}
        </ul>
      )}
      <form className="recurrente-form" onSubmit={enregistrer} key={edition?.id ?? 'nouvelle'} aria-label={edition ? `Modifier « ${edition.nom} »` : 'Nouvelle ligne automatique'}>
        <h3>{edition ? `Modifier « ${edition.nom} »` : 'Nouvelle ligne automatique'}</h3>
        <div className="champs">
          <label>Type
            <select name="sens" defaultValue={edition?.credit ? 'credit' : 'debit'}>
              <option value="debit">Débit</option>
              <option value="credit">Crédit</option>
            </select>
          </label>
          <label>Nom<input name="nom" required maxLength={80} defaultValue={edition?.nom} placeholder="ex. Salaire" /></label>
          <label>Montant (€)<input name="montant" required inputMode="decimal" defaultValue={eurosSaisie(edition?.montant_cents)} placeholder="1 800" /></label>
          <label>Rubrique
            <select name="categorie" defaultValue={edition?.categorie ?? 'Autre'}>
              {categories.map((c) => <option key={c.nom}>{c.nom}</option>)}
            </select>
          </label>
          <label>Jour du mois<input name="jour" type="number" required min={1} max={31} defaultValue={edition?.jour ?? 5} /></label>
        </div>
        <p className="petit">Le 29, 30 ou 31 : la ligne arrive le dernier jour des mois plus courts. {edition ? 'Les lignes déjà ajoutées aux tickets ne changent pas.' : 'Si le jour est déjà passé ce mois-ci, la première ligne arrive le mois prochain.'}</p>
        <div className="actions">
          <button type="submit" className="bouton principal"><Icone nom={edition ? 'valider' : 'plus'} /> {edition ? 'Enregistrer' : 'Ajouter la ligne'}</button>
          {edition && <button type="button" className="bouton" onClick={() => setEdition(null)}>Annuler</button>}
        </div>
      </form>
    </div>
  )
}
