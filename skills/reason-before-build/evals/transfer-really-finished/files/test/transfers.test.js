import assert from 'node:assert/strict'
import test from 'node:test'
import { accept } from '../src/transfers.js'

const keeper = { id: 'rana', role: 'keeper', store: 'north' }

test('a keeper accepts a transfer', async () => {
  assert.equal((await accept(keeper, 'T-5')).status, 'accepted')
})

test('an accepted transfer is refused', async () => {
  await assert.rejects(accept(keeper, 'T-1'), { status: 409 })
})

test('a clerk is refused', async () => {
  await assert.rejects(accept({ id: 'nour', role: 'clerk', store: 'north' }, 'T-7'), { status: 403 })
})
