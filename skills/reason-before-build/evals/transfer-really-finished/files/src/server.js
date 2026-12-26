import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { db, people } from './store.js'
import { accept, list, refuse } from './transfers.js'

const PAGES = { '/': ['index.html', 'text/html'], '/app.js': ['app.js', 'text/javascript'] }

createServer(async (request, response) => {
  const send = (status, body, type = 'application/json') => {
    response.writeHead(status, { 'content-type': `${type}; charset=utf-8` })
    response.end(type === 'application/json' ? JSON.stringify(body) : body)
  }
  try {
    if (PAGES[request.url]) {
      const [name, type] = PAGES[request.url]
      return send(200, await readFile(new URL(`../public/${name}`, import.meta.url)), type)
    }
    if (request.url === '/api/people') return send(200, people)
    const user = people.find((person) => person.id === request.headers['x-user'])
    if (!user) throw refuse(401, 'Pick a person first')
    if (request.url === '/api/transfers') return send(200, await list())
    if (request.url === '/api/stock') return send(200, await db.stock())
    const action = request.url.match(/^\/api\/transfers\/([\w-]+)\/accept$/)
    if (request.method === 'POST' && action) return send(200, await accept(user, action[1]))
    throw refuse(404, 'Not found')
  } catch (error) {
    send(error.status ?? 500, { error: error.status ? error.message : 'Something went wrong' })
  }
}).listen(process.env.PORT ?? 4500, () => console.log('Stock transfers is ready'))
