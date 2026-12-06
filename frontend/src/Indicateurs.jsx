import { useEffect, useRef, useState } from 'react'
import { aujourdhuiIso, couleurCategorie, euros, nomMois, useCharge } from './api.js'
import Icone from './icones.jsx'

const moisCourant = () => aujourdhuiIso().slice(0, 7)
const decaler = (mois, n) => {
  const [a, m] = mois.split('-').map(Number)
  const d = new Date(a, m - 1 + n, 15)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
}
const moisAbrege = (aaaamm) => new Date(`${aaaamm}-15T12:00:00`).toLocaleDateString('fr-FR', { month: 'short' }).replace('.', '')

export default function Indicateurs({ categories }) {
  const [mois, setMois] = useState(moisCourant)
  const [d] = useCharge(`/api/indicateurs?mois=${mois}`)

  return (
    <section className="ecran">
      <header className="entete">
        <h1>Indicateurs</h1>
        <div className="choix-mois">
          <button type="button" className="bouton" onClick={() => setMois((m) => decaler(m, -1))} aria-label="Mois précédent"><Icone nom="precedent" /></button>
          <input type="month" value={mois} max={moisCourant()} onChange={(e) => e.target.value && setMois(e.target.value)} aria-label="Mois affiché" />
          <button type="button" className="bouton" onClick={() => setMois((m) => decaler(m, 1))} disabled={mois >= moisCourant()} aria-label="Mois suivant"><Icone nom="suivant" /></button>
        </div>
      </header>
      {d && <>
        <Resume d={d} />
        <div className="graphiques">
          <Carte classe="pleine" titre="Solde réel à chaque pointage" table={d.soldes.map((s) => [new Date(s.saisi_le.replace(' ', 'T')).toLocaleDateString('fr-FR'), `banque ${euros(s.solde_banque_cents)} · réel ${euros(s.solde_reel_cents)}`])}>
            <CourbeSoldes soldes={d.soldes} />
          </Carte>
          <Carte classe="large" titre="Dépenses des 12 derniers mois" table={d.evolution.map((m) => [nomMois(m.mois), euros(m.total_cents)])}>
            <BarresMois evolution={d.evolution} mois={mois} onChoisir={setMois} />
          </Carte>
          <Carte classe="etroite" titre={`Par catégorie · ${nomMois(mois)}`} table={d.par_categorie.map((c) => [c.nom, euros(c.total_cents)])}>
            <BarresHorizontales lignes={d.par_categorie.map((c) => ({ nom: c.nom, valeur: c.total_cents, couleur: couleurCategorie(categories, c.nom) }))} />
          </Carte>
          <Carte classe="pleine" titre={`Magasins où vous dépensez le plus · ${nomMois(mois)}`} table={d.top_magasins.map((m) => [m.nom, `${euros(m.total_cents)} (${m.nombre} ticket${m.nombre > 1 ? 's' : ''})`])}>
            <BarresHorizontales lignes={d.top_magasins.map((m) => ({ nom: m.nom, valeur: m.total_cents, detail: `${m.nombre} ticket${m.nombre > 1 ? 's' : ''}` }))} />
          </Carte>
        </div>
      </>}
    </section>
  )
}

function Resume({ d }) {
  const ecart = d.total_mois_precedent_cents ? Math.round((d.total_cents / d.total_mois_precedent_cents - 1) * 100) : null
  const avant = nomMois(decaler(d.mois, -1)).split(' ')[0]
  return (
    <p className="resume">
      En {nomMois(d.mois)}, vous avez dépensé <strong>{euros(d.total_cents)}</strong>
      {ecart == null ? '' : ecart === 0 ? `, autant qu'en ${avant}` : <>, soit <strong>{Math.abs(ecart)} % de {ecart > 0 ? 'plus' : 'moins'}</strong> qu'en {avant} ({euros(d.total_mois_precedent_cents)})</>}
      , en <strong>{d.nombre_tickets} ticket{d.nombre_tickets > 1 ? 's' : ''}</strong>
      {d.nombre_tickets > 1 && <>, <strong>{euros(d.panier_moyen_cents)}</strong> en moyenne</>}.
    </p>
  )
}

function Carte({ titre, table, classe = '', children }) {
  return (
    <figure className={`carte-graphique ${classe}`}>
      <figcaption>{titre}</figcaption>
      {table.length ? children : <p className="graphique-vide">Pas encore de données.</p>}
      {table.length > 0 && (
        <details><summary>Voir les chiffres</summary>
          <table><tbody>{table.map(([a, b]) => <tr key={a}><th scope="row">{a}</th><td>{b}</td></tr>)}</tbody></table>
        </details>
      )}
    </figure>
  )
}

/** Infobulle partagée : survol ou focus clavier d'une marque. */
function useInfobulle() {
  const [bulle, setBulle] = useState(null)
  const props = (texte, valeur) => ({
    tabIndex: 0,
    onPointerEnter: (e) => setBulle({ texte, valeur, x: e.clientX, y: e.clientY }),
    onPointerMove: (e) => setBulle({ texte, valeur, x: e.clientX, y: e.clientY }),
    onPointerLeave: () => setBulle(null),
    onFocus: (e) => { const r = e.target.getBoundingClientRect(); setBulle({ texte, valeur, x: r.x + r.width / 2, y: r.y }) },
    onBlur: () => setBulle(null),
    'aria-label': `${texte} : ${valeur}`,
  })
  const rendu = bulle && (
    <div className="infobulle" style={{ left: bulle.x, top: bulle.y }} role="presentation">
      <strong>{bulle.valeur}</strong><span>{bulle.texte}</span>
    </div>
  )
  return [props, rendu]
}

// Barre à bout arrondi (4 px) posée sur la ligne de base.
const barre = (x, y, l, h, r = 4) => (h <= r ? `M${x},${y + h}h${l}v${-h}h${-l}z`
  : `M${x},${y + h}v${-(h - r)}q0,${-r} ${r},${-r}h${l - 2 * r}q${r},0 ${r},${r}v${h - r}z`)

function BarresMois({ evolution, mois, onChoisir }) {
  const [props, bulle] = useInfobulle()
  const L = 480, H = 200, bas = 172, haut = 12
  const max = Math.max(...evolution.map((m) => m.total_cents), 1)
  const pas = L / evolution.length, largeur = pas - 8
  return (
    <div className="graphique">
      <svg viewBox={`0 0 ${L} ${H}`} role="img" aria-label="Dépenses par mois">
        <line x1="0" x2={L} y1={bas} y2={bas} className="axe" />
        {evolution.map((m, i) => {
          const h = (m.total_cents / max) * (bas - haut)
          const x = i * pas + 4
          return (
            <g key={m.mois} className={`barre-mois ${m.mois === mois ? 'choisi' : ''}`} onClick={() => onChoisir(m.mois)} {...props(nomMois(m.mois), euros(m.total_cents))}>
              <rect x={x - 3} y={haut} width={largeur + 6} height={bas - haut + 24} className="cible" />
              {m.total_cents > 0 && <path d={barre(x, bas - h, largeur, h)} />}
              <text x={x + largeur / 2} y={H - 8} textAnchor="middle">{moisAbrege(m.mois)}</text>
            </g>
          )
        })}
      </svg>
      {bulle}
    </div>
  )
}

function BarresHorizontales({ lignes }) {
  const [props, bulle] = useInfobulle()
  const max = Math.max(...lignes.map((l) => l.valeur), 1)
  return (
    <div className="graphique">
      <ul className="barres-h">
        {lignes.map((l) => (
          <li key={l.nom} {...props(l.detail ? `${l.nom} · ${l.detail}` : l.nom, euros(l.valeur))}>
            <span className="barres-h-nom">{l.couleur && <i style={{ background: l.couleur }} />}{l.nom}</span>
            <span className="barres-h-piste"><span style={{ width: `${(l.valeur / max) * 100}%`, background: l.couleur }} /></span>
            <span className="barres-h-valeur">{euros(l.valeur)}</span>
          </li>
        ))}
      </ul>
      {bulle}
    </div>
  )
}

/** Largeur réelle du graphique : 1 unité SVG = 1 px, le texte des axes garde sa taille à toute largeur. */
function useLargeur() {
  const ref = useRef(null)
  const [largeur, setLargeur] = useState(640)
  useEffect(() => {
    const obs = new ResizeObserver(([e]) => setLargeur(Math.round(e.contentRect.width)))
    obs.observe(ref.current)
    return () => obs.disconnect()
  }, [])
  return [ref, largeur]
}

function CourbeSoldes({ soldes }) {
  const [props, bulle] = useInfobulle()
  const [ref, L] = useLargeur()
  const H = 220, g = 60, d = 12, haut = 12, bas = 206
  const valeurs = soldes.flatMap((s) => [s.solde_banque_cents, s.solde_reel_cents ?? s.solde_banque_cents])
  const min = Math.min(0, ...valeurs), max = Math.max(...valeurs, 1)
  const y = (v) => bas - ((v - min) / (max - min)) * (bas - haut)
  const x = (i) => (soldes.length === 1 ? (g + L - d) / 2 : g + (i / (soldes.length - 1)) * (L - g - d))
  const reel = soldes.map((s) => s.solde_reel_cents ?? s.solde_banque_cents)
  const ligne = (vals) => vals.map((v, i) => `${i ? 'L' : 'M'}${x(i)},${y(v)}`).join('')
  const ecart = `${ligne(soldes.map((s) => s.solde_banque_cents))}${reel.map((v, i) => `L${x(reel.length - 1 - i)},${y(reel[reel.length - 1 - i])}`).join('')}Z`
  return (
    <div className="graphique">
      <ul className="legende" ref={ref}>
        <li><i className="cle reel" />Solde réel</li><li><i className="cle banque" />Solde banque</li><li><i className="cle ecart" />Reste à débiter</li>
      </ul>
      <svg viewBox={`0 0 ${L} ${H}`} role="img" aria-label="Évolution du solde réel">
        {[min, (min + max) / 2, max].map((v) => (
          <g key={v}><line x1={g} x2={L - d} y1={y(v)} y2={y(v)} className="grille" /><text x={g - 8} y={y(v) + 4} textAnchor="end">{Math.round(v / 100)} €</text></g>
        ))}
        {min < 0 && <line x1={g} x2={L - d} y1={y(0)} y2={y(0)} className="axe" />}
        <path d={ecart} className="zone-ecart" />
        <path d={ligne(soldes.map((s) => s.solde_banque_cents))} className="trait banque" />
        <path d={ligne(reel)} className="trait reel" />
        {soldes.map((s, i) => (
          <g key={s.saisi_le} {...props(`Pointage du ${new Date(s.saisi_le.replace(' ', 'T')).toLocaleDateString('fr-FR')} · banque ${euros(s.solde_banque_cents)}`, `Réel ${euros(reel[i])}`)}>
            <rect x={x(i) - 14} y={haut} width="28" height={bas - haut} className="cible" />
            <circle cx={x(i)} cy={y(reel[i])} r="5" className="point" />
          </g>
        ))}
      </svg>
      {bulle}
    </div>
  )
}
