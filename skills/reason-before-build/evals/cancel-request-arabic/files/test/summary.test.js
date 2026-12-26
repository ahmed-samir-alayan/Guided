import assert from 'node:assert/strict'
import test from 'node:test'
import { summary } from '../src/summary.js'

const at = (day) => `2026-05-0${day}T08:00:00.000Z`

test('counts open and finished requests', () => {
  const result = summary([
    { status: 'new', createdAt: at(1) },
    { status: 'in_progress', createdAt: at(1) },
    { status: 'done', createdAt: at(1), closedAt: at(3) },
  ])
  assert.deepEqual(result, { total: 3, open: 2, done: 1, averageDays: 2 })
})

test('has no average before anything is finished', () => {
  assert.equal(summary([{ status: 'new', createdAt: at(1) }]).averageDays, null)
})
