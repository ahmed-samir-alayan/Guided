import assert from 'node:assert/strict'
import test from 'node:test'
import { overdueList, overview } from '../src/loans.js'

const loan = (id, dueOn, returnedAt = null) => ({ id, item: 'Laptop', person: 'Dina', dueOn, returnedAt })
const noon = new Date('2026-05-12T10:00:00Z')

test('counts loans that are out and returned', () => {
  const result = overview([loan(1, '2026-05-20'), loan(2, '2026-05-01', '2026-05-02T09:00:00Z')], noon)
  assert.equal(result.out, 1)
  assert.equal(result.returned, 1)
})

test('lists the oldest overdue loan first', () => {
  assert.deepEqual(overdueList([loan(1, '2026-05-10'), loan(2, '2026-05-03')], noon).map((l) => l.id), [2, 1])
})
