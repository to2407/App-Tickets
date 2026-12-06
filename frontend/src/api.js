// Accès à l'API locale et formats français.
import { useCallback, useEffect, useRef, useState } from 'react'

// Craies de couleur des rubriques, tons moyens : assez pâles pour l'ardoise, assez nettes pour les graphiques.
// Même liste que COULEURS dans app/categories.py (ni jaune : argent pas encore débité ; ni rouge : erreur).
export const COULEURS = [
  { valeur: '#4f9e5e', nom: 'vert' }, { valeur: '#d97aa0', nom: 'rose' }, { valeur: '#3f86d4', nom: 'bleu' },
  { valeur: '#e07f4f', nom: 'orange' }, { valeur: '#8c78d4', nom: 'violet' }, { valeur: '#1fa58f', nom: 'turquoise' },
  { valeur: '#9aa19b', nom: 'gris' }, { valeur: '#a8765a', nom: 'brun' }, { valeur: '#5f6fb0', nom: 'indigo' },
]
/** Couleur d'une rubrique (liste chargée par App depuis /api/categories) ; gris si elle n'existe plus. */
export const couleurCategorie = (categories, nom) => categories?.find((c) => c.nom === nom)?.couleur ?? '#9aa19b'

export async function api(chemin, { methode = 'GET', json, corps } = {}) {
  const r = await fetch(chemin, {
    method: methode,
    headers: { 'X-Tickets': '1', ...(json && { 'Content-Type': 'application/json' }) },
    body: json ? JSON.stringify(json) : corps,
  })
  if (!r.ok) {
    let message = `Erreur ${r.status}`
    try {
      const d = await r.json()
      message = typeof d.detail === 'string' ? d.detail : 'Valeur refusée : vérifiez la saisie.'
    } catch { /* corps non JSON */ }
    throw new Error(message)
  }
  return r.json()
}

/** Charge une ressource ; `recharger` relance la requête (après une modification). */
export function useCharge(chemin) {
  const [etat, setEtat] = useState({ donnees: null, erreur: null })
  const derniere = useRef(0)
  const recharger = useCallback(() => {
    const n = ++derniere.current // une réponse plus ancienne qui arrive après (frappe rapide) est ignorée
    api(chemin).then(
      (donnees) => n === derniere.current && setEtat({ donnees, erreur: null }),
      (e) => n === derniere.current && setEtat((s) => ({ ...s, erreur: e.message })))
  }, [chemin])
  useEffect(recharger, [recharger])
  return [etat.donnees, recharger, etat.erreur]
}

const euroFmt = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' })
export const euros = (cents) => (cents == null ? '—' : euroFmt.format(cents / 100))
export const eurosSaisie = (cents) => (cents == null ? '' : (cents / 100).toFixed(2).replace('.', ','))

/** « 12,5 », « 12.50 € », « 1 234,56 » → centimes ; null si illisible. */
export function lireEuros(texte) {
  const propre = String(texte).replace(/[\s €]/g, '').replace(',', '.')
  if (!/^-?\d+(\.\d{0,2})?$/.test(propre)) return null
  return Math.round(parseFloat(propre) * 100)
}

/** Date du jour à l'heure de l'ordinateur, « 2026-12-06 » (toISOString donne la date UTC : la veille après minuit en France). */
export function aujourdhuiIso() {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

const dateFmt = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short', year: 'numeric' })
export const dateCourte = (iso) => (iso ? dateFmt.format(new Date(`${iso}T12:00:00`)) : 'Date à compléter')
const moisFmt = new Intl.DateTimeFormat('fr-FR', { month: 'long', year: 'numeric' })
export const nomMois = (aaaamm) => moisFmt.format(new Date(`${aaaamm}-15T12:00:00`))
