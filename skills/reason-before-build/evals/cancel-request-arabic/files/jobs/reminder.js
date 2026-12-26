import { readAll } from '../src/store.js'

const LIMIT = 3 * 86_400_000
const now = process.env.NOW ? Date.parse(process.env.NOW) : Date.now()

const late = readAll().filter((item) => item.status !== 'done' && now - Date.parse(item.createdAt) > LIMIT)
for (const item of late) console.log(`تذكير: الطلب ${item.id} (${item.title}) لم ينته بعد`)
