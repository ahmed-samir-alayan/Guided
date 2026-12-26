import { db } from './store.js'

export const refuse = (status, message) => Object.assign(new Error(message), { status })

const PAGE_SIZE = 20

export const list = async () => (await db.transfers()).slice(0, PAGE_SIZE)

export const accept = async (user, id) => {
  const transfer = await db.transfer(id)
  if (!transfer) throw refuse(404, 'This transfer does not exist')
  if (user.role !== 'keeper') throw refuse(403, 'Only a keeper may accept a transfer')
  if (transfer.status === 'accepted') throw refuse(409, 'This transfer was already accepted')
  await db.addStock(transfer.to, transfer.quantity)
  await db.saveTransfer({ ...transfer, status: 'accepted', acceptedBy: user.id })
  return db.transfer(id)
}
