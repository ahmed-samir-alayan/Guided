import { people } from './store.js'

const STATUS = { new: 'جديد', in_progress: 'قيد التنفيذ', done: 'منتهي' }
const nameOf = (id) => people.find((person) => person.id === id)?.name ?? ''

export const toCsv = (items) =>
  ['الرقم,العنوان,صاحب الطلب,الحالة,تاريخ الإنشاء', ...items.map((item) =>
    [item.id, item.title, nameOf(item.ownerId), STATUS[item.status], item.createdAt.slice(0, 10)].join(','))].join('\n')
