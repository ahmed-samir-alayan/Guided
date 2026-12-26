import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createStore } from '../src/store.js'
import { decide, reviewQueue } from '../src/review.js'

const person = (store, id) => store.people.find((item) => item.id === id)

test('a manager sees waiting requests from their own team only', () => {
  const store = createStore()
  assert.deepEqual(reviewQueue(store, person(store, 'omar')).map((item) => item.id), ['L-1'])
  assert.deepEqual(reviewQueue(store, person(store, 'laila')), [])
})

test('declining needs a reason', () => {
  const store = createStore()
  assert.throws(() => decide(store, person(store, 'omar'), 'L-1', { decision: 'declined' }), { status: 400 })
})

test('nobody outside the team can review', () => {
  const store = createStore()
  assert.throws(() => decide(store, person(store, 'laila'), 'L-1', { decision: 'approved' }), { status: 403 })
})
