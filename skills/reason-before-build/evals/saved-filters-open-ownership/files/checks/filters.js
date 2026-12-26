import { test } from 'node:test'
import assert from 'node:assert/strict'
import { applyFilter } from '../src/filters.js'

test('an empty filter keeps every ticket', () => {
  assert.equal(applyFilter([{ status: 'open' }, { status: 'closed' }], {}).length, 2)
})
