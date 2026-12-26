import { readFileSync } from 'node:fs'
import { now, officeDay } from './clock.js'

export const loans = () => JSON.parse(readFileSync(new URL('../data/loans.json', import.meta.url), 'utf8'))

export const overview = (items, moment = now()) => ({
  out: items.filter((loan) => !loan.returnedAt).length,
  overdue: items.filter((loan) => !loan.returnedAt && new Date(loan.dueOn) < moment).length,
  returned: items.filter((loan) => loan.returnedAt).length,
})

export const overdueList = (items, moment = now()) =>
  items.filter((loan) => !loan.returnedAt && loan.dueOn < officeDay(moment)).sort((a, b) => a.dueOn.localeCompare(b.dueOn))
