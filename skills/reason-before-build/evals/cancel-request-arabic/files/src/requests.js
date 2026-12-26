import { readAll, save } from './store.js'

export const refuse = (status, code) => Object.assign(new Error(code), { status })

const PAGE = 10

export const visible = (user) => readAll().filter((item) => user.role === 'technician' || item.ownerId === user.id)

export const listFor = (user) =>
  visible(user).sort((a, b) => b.createdAt.localeCompare(a.createdAt)).slice(0, PAGE)

const find = (id) => {
  const item = readAll().find((row) => row.id === id)
  if (!item) throw refuse(404, 'not_found')
  return item
}

export const start = (user, id, now) => {
  const item = find(id)
  if (user.role !== 'technician') throw refuse(403, 'not_allowed')
  if (item.status !== 'new') throw refuse(409, 'already_started')
  return save({ ...item, status: 'in_progress', technicianId: user.id, startedAt: now })
}

export const finish = (user, id, now) => {
  const item = find(id)
  if (item.status !== 'in_progress') throw refuse(409, 'not_started')
  if (item.technicianId !== user.id) throw refuse(403, 'not_allowed')
  return save({ ...item, status: 'done', closedAt: now })
}
