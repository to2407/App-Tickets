// Montants tapés à la main (tickets, solde de la banque) → centimes. Lancer : pnpm test
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { lireEuros } from '../src/api.js'

test('les écritures françaises courantes donnent le bon montant', () => {
  assert.equal(lireEuros('12,5'), 1250)
  assert.equal(lireEuros('12.50 €'), 1250)
  assert.equal(lireEuros('1 234,56'), 123456)
  assert.equal(lireEuros('1 234,56 €'), 123456) // espaces insécables, comme dans « 1 234,56 € » affiché
  assert.equal(lireEuros('19,99'), 1999) // pas d'erreur d'arrondi
  assert.equal(lireEuros('-3,20'), -320)
})

test('ce qui est ambigu ou illisible est refusé', () => {
  for (const texte of ['', 'abc', '12,345', '1.234,56', '12,5,0']) assert.equal(lireEuros(texte), null, texte)
})
