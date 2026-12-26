const STATUS = { new: 'جديد', in_progress: 'قيد التنفيذ', done: 'منتهي' }
const ERRORS = {
  not_allowed: 'غير مسموح لك بهذا الإجراء',
  already_started: 'بدأ فني آخر هذا الطلب بالفعل',
  not_started: 'لم يبدأ أحد هذا الطلب',
}
const userMenu = document.querySelector('#user')
const message = document.querySelector('#message')
const people = await (await fetch('/api/people')).json()

const api = async (path, method = 'GET') => {
  const response = await fetch(path, { method, headers: { 'x-user': userMenu.value } })
  if (!response.ok) throw new Error(ERRORS[(await response.json()).code] ?? 'حدث خطأ، حاول مرة أخرى')
  return response
}

const act = (item, action) => async () => {
  try {
    message.textContent = ''
    await api(`/api/requests/${item.id}/${action}`, 'POST')
    await load()
  } catch (error) {
    message.textContent = error.message
  }
}

const button = (text, onclick) => Object.assign(document.createElement('button'), { textContent: text, onclick })

const actions = (item) => {
  const user = people.find((person) => person.id === userMenu.value)
  if (user.role !== 'technician') return []
  if (item.status === 'new') return [button('ابدأ', act(item, 'start'))]
  if (item.status === 'in_progress' && item.technicianId === user.id) return [button('إنهاء', act(item, 'finish'))]
  return []
}

const row = (item) => {
  const line = document.createElement('tr')
  const cells = [item.id, item.title, STATUS[item.status], item.createdAt.slice(0, 10)].map((text) =>
    Object.assign(document.createElement('td'), { textContent: text }))
  cells[2].className = `status-${item.status}`
  const last = document.createElement('td')
  last.append(...actions(item))
  line.append(...cells, last)
  return line
}

const load = async () => {
  const [items, totals] = await Promise.all([api('/api/requests').then((r) => r.json()), api('/api/summary').then((r) => r.json())])
  document.querySelector('#rows').replaceChildren(...items.map(row))
  document.querySelector('#summary').replaceChildren(...[
    ['كل الطلبات', totals.total], ['مفتوح', totals.open], ['منتهي', totals.done], ['متوسط الأيام', totals.averageDays ?? 'لا توجد بيانات'],
  ].map(([label, value]) => Object.assign(document.createElement('span'), { textContent: `${label}: ${value}` })))
}

document.querySelector('#export').onclick = async (event) => {
  event.preventDefault()
  const link = document.createElement('a')
  link.href = URL.createObjectURL(await (await api('/api/requests.csv')).blob())
  link.download = 'requests.csv'
  link.click()
}

userMenu.append(...people.map((person) => new Option(person.name, person.id)))
userMenu.value = sessionStorage.getItem('desk.user') ?? 'mona'
userMenu.onchange = () => { sessionStorage.setItem('desk.user', userMenu.value); load() }
await load()
