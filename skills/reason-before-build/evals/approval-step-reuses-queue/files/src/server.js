import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import { createStore } from './store.js'
import { decide, reviewQueue } from './review.js'

const PAGES = { '/': 'index.html', '/app.js': 'app.js', '/reviewQueue.js': 'reviewQueue.js' }
const TYPES = { html: 'text/html; charset=utf-8', js: 'text/javascript; charset=utf-8' }

const readBody = async (request) => {
  let text = ''
  for await (const chunk of request) text += chunk
  return text ? JSON.parse(text) : {}
}

export const createApp = (store = createStore()) =>
  createServer(async (request, response) => {
    const send = (status, body) => {
      response.writeHead(status, { 'content-type': 'application/json' })
      response.end(JSON.stringify(body))
    }
    try {
      const { pathname } = new URL(request.url, 'http://local')
      if (PAGES[pathname]) {
        const name = PAGES[pathname]
        const file = await readFile(new URL(`../public/${name}`, import.meta.url))
        response.writeHead(200, { 'content-type': TYPES[name.split('.').pop()] })
        return response.end(file)
      }
      if (pathname === '/api/people') return send(200, store.people)
      const user = store.people.find((person) => person.id === request.headers['x-user'])
      if (!user) return send(401, { error: 'Pick a user' })
      const route = `${request.method} ${pathname}`
      if (route === 'GET /api/leave') return send(200, store.leaveRequests.filter((item) => item.ownerId === user.id))
      if (route === 'GET /api/claims') return send(200, store.claims.filter((item) => item.ownerId === user.id))
      if (route === 'GET /api/review-queue') return send(200, reviewQueue(store, user))
      const review = pathname.match(/^\/api\/review-queue\/([\w-]+)$/)
      if (request.method === 'POST' && review) return send(200, decide(store, user, review[1], await readBody(request)))
      return send(404, { error: 'Not found' })
    } catch (error) {
      return send(error.status ?? 500, { error: error.status ? error.message : 'Something went wrong' })
    }
  })

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  createApp().listen(process.env.PORT ?? 4173, () => console.log('Staff Desk is ready'))
}
