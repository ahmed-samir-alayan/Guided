const wait = (ms) => new Promise((done) => setTimeout(done, ms))

export const people = [
  { id: 'rana', name: 'Rana Fouad', role: 'keeper', store: 'north' },
  { id: 'sami', name: 'Sami Lotfy', role: 'keeper', store: 'south' },
  { id: 'nour', name: 'Nour Adly', role: 'clerk', store: 'north' },
]

const items = ['Printer paper A4, 80 g, box of 5', 'Blue pens', 'Desk lamp', 'Stapler', 'Notebook, ruled, A5']
const transfers = Array.from({ length: 26 }, (_, i) => ({
  id: `T-${i + 1}`, item: items[i % items.length], quantity: 5 + (i % 4) * 5, cost: 12.5 * (1 + (i % 3)),
  from: i % 2 ? 'north' : 'south', to: i % 2 ? 'south' : 'north', status: i < 3 ? 'accepted' : 'sent',
}))
const stock = { north: 100, south: 100 }

// Stands in for a database on another machine.
export const db = {
  transfers: async () => { await wait(5); return structuredClone(transfers) },
  transfer: async (id) => { await wait(5); return structuredClone(transfers.find((row) => row.id === id)) },
  saveTransfer: async (next) => { await wait(5); transfers.splice(transfers.findIndex((row) => row.id === next.id), 1, next) },
  addStock: async (store, quantity) => { await wait(5); stock[store] += quantity },
  stock: async () => { await wait(5); return { ...stock } },
}
