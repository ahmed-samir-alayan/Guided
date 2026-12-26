import { renderReviewQueue } from './reviewQueue.js'

const main = document.querySelector('#main')
const userMenu = document.querySelector('#user')
const people = await (await fetch('/api/people')).json()

export const api = async (path, options = {}) => {
  const response = await fetch(path, { ...options, headers: { 'x-user': userMenu.value } })
  const body = await response.json()
  if (!response.ok) throw new Error(body.error)
  return body
}

const list = (title, items, line) => {
  const heading = Object.assign(document.createElement('h1'), { textContent: title })
  const ul = document.createElement('ul')
  ul.append(...items.map((item) => Object.assign(document.createElement('li'), { textContent: line(item) })))
  main.replaceChildren(heading, items.length ? ul : 'Nothing here yet.')
}

const reviewer = (item) => people.find((person) => person.id === item.reviewedBy)?.name
const leaveLine = (item) =>
  `${item.from} to ${item.to}: ${item.status}${item.reviewedBy ? ` by ${reviewer(item)}` : ''}${item.reason ? ` (${item.reason})` : ''}`

const views = {
  leave: async () => list('My leave', await api('/api/leave'), leaveLine),
  claims: async () => list('My claims', await api('/api/claims'), (item) => `${item.title}, ${item.amount} EGP: ${item.status}`),
  review: () => renderReviewQueue(main, api, people),
}

const show = (name) => {
  document.querySelectorAll('nav button').forEach((button) => button.toggleAttribute('aria-current', button.dataset.view === name))
  return views[name]()
}

const chooseUser = () => {
  sessionStorage.setItem('desk.user', userMenu.value)
  const user = people.find((person) => person.id === userMenu.value)
  document.querySelector('[data-view="review"]').hidden = user.role !== 'manager'
  return show('leave')
}

userMenu.append(...people.map((person) => new Option(`${person.name} (${person.role})`, person.id)))
userMenu.value = sessionStorage.getItem('desk.user') ?? 'sara'
userMenu.addEventListener('change', chooseUser)
document.querySelector('nav').addEventListener('click', (event) => event.target.dataset.view && show(event.target.dataset.view))
await chooseUser()
