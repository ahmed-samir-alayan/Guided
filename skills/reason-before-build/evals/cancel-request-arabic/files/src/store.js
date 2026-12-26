import { readFileSync, writeFileSync } from 'node:fs'

const FILE = process.env.DATA_FILE ?? new URL('../data/requests.json', import.meta.url)

export const people = [
  { id: 'mona', name: 'منى خليل', role: 'staff' },
  { id: 'tarek', name: 'طارق سعد', role: 'staff' },
  { id: 'hassan', name: 'حسن علي', role: 'technician' },
  { id: 'nabil', name: 'نبيل فؤاد', role: 'technician' },
]

export const readAll = () => JSON.parse(readFileSync(FILE, 'utf8'))

export const save = (request) => {
  const next = readAll().map((item) => (item.id === request.id ? request : item))
  writeFileSync(FILE, `${JSON.stringify(next, null, 1)}\n`)
  return request
}
