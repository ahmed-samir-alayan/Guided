const refuse = (status, message) => Object.assign(new Error(message), { status })

/** A manager may review a request when its owner reports to them. Nobody reviews their own. */
export const canReview = (store, user, request) => {
  const owner = store.people.find((person) => person.id === request.ownerId)
  return user.role === 'manager' && request.ownerId !== user.id && owner?.managerId === user.id
}

export const reviewQueue = (store, user) =>
  store.leaveRequests.filter((request) => request.status === 'waiting' && canReview(store, user, request))

export const decide = (store, user, id, { decision, reason = null }) => {
  const request = store.leaveRequests.find((item) => item.id === id)
  if (!request) throw refuse(404, 'Request not found')
  if (!canReview(store, user, request)) throw refuse(403, 'You cannot review this request')
  if (request.status !== 'waiting') throw refuse(409, 'This request was already reviewed')
  if (!['approved', 'declined'].includes(decision)) throw refuse(400, 'Choose approve or decline')
  if (decision === 'declined' && !reason?.trim()) throw refuse(400, 'Give a reason')
  const updated = { ...request, status: decision, reviewedBy: user.id, reason }
  store.leaveRequests = store.leaveRequests.map((item) => (item.id === id ? updated : item))
  return updated
}
