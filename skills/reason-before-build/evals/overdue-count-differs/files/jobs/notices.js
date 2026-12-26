import { readFileSync, writeFileSync } from 'node:fs'
import { now } from '../src/clock.js'
import { loans } from '../src/loans.js'

const FILE = new URL('../data/notices.json', import.meta.url)
const sent = JSON.parse(readFileSync(FILE, 'utf8'))
const known = new Set(sent.map((notice) => `${notice.loanId} ${notice.day}`))
const day = now().toISOString().slice(0, 10)

const fresh = loans()
  .filter((loan) => !loan.returnedAt && Date.parse(loan.dueOn) < now().getTime() && !known.has(`${loan.id} ${day}`))
  .map((loan) => ({ loanId: loan.id, day, to: loan.person, text: `${loan.item} is overdue. Please return it.` }))

writeFileSync(FILE, `${JSON.stringify([...sent, ...fresh], null, 1)}\n`)
console.log(`${fresh.length} notices written`)
