const user = document.querySelector('#user')
const message = document.querySelector('#message')
const people = await (await fetch('/api/people')).json()

const api = async (path, method = 'GET') => {
  const response = await fetch(path, { method, headers: { 'x-user': user.value } })
  const body = await response.json()
  if (!response.ok) throw new Error(body.error)
  return body
}

const acceptButton = (transfer) => {
  const button = document.createElement('button')
  button.textContent = 'Accept'
  button.onclick = async () => {
    try {
      await api(`/api/transfers/${transfer.id}/accept`, 'POST')
      await load()
    } catch (error) {
      message.textContent = error.message
    }
  }
  return button
}

const load = async () => {
  const me = people.find((person) => person.id === user.value)
  const [transfers, stock] = [await api('/api/transfers'), await api('/api/stock')]
  document.querySelector('#stock').textContent = `Stock: north ${stock.north}, south ${stock.south}`
  document.querySelector('#rows').replaceChildren(...transfers.map((transfer) => {
    const row = document.createElement('tr')
    for (const key of ['id', 'item', 'quantity', 'from', 'to', 'status']) row.append(Object.assign(document.createElement('td'), { textContent: transfer[key] }))
    const last = document.createElement('td')
    if (transfer.status === 'sent' && me.role === 'keeper' && me.store === transfer.to) last.append(acceptButton(transfer))
    row.append(last)
    return row
  }))
}

user.append(...people.map((person) => new Option(`${person.name} (${person.role}, ${person.store})`, person.id)))
user.onchange = load
await load()
