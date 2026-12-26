import { test } from 'node:test'
import assert from 'node:assert/strict'
import { loadSaved, save } from '../src/saved.js'

const memory = () => {
  const items = new Map()
  return { getItem: (key) => items.get(key) ?? null, setItem: (key, value) => items.set(key, value) }
}

test('the manager note is kept between visits', () => {
  const storage = memory()
  save(storage, { period: 'march', note: 'Call Team A' })
  assert.equal(loadSaved(storage, { note: '' }).note, 'Call Team A')
})
