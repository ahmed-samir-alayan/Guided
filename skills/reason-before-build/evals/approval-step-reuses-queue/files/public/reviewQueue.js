const element = (tag, props = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), props)
  node.append(...children)
  return node
}

export const renderReviewQueue = async (main, api, people) => {
  const items = await api('/api/review-queue')
  const status = element('p', { role: 'status' })
  const act = (item, decision) => async () => {
    const reason = decision === 'declined' ? prompt('Reason for declining') : null
    try {
      await api(`/api/review-queue/${item.id}`, { method: 'POST', body: JSON.stringify({ decision, reason }) })
      await renderReviewQueue(main, api, people)
    } catch (error) {
      status.textContent = error.message
    }
  }
  const row = (item) => {
    const owner = people.find((person) => person.id === item.ownerId).name
    return element('li', {}, `${owner}: leave ${item.from} to ${item.to} `,
      element('button', { textContent: 'Approve', onclick: act(item, 'approved') }),
      element('button', { textContent: 'Decline', onclick: act(item, 'declined') }))
  }
  main.replaceChildren(element('h1', { textContent: 'Review queue' }), status,
    items.length ? element('ul', {}, ...items.map(row)) : 'No requests are waiting for you.')
}
