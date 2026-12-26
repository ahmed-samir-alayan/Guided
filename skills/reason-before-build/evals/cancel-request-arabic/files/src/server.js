import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'
import { people } from './store.js'
import { finish, listFor, refuse, start, visible } from './requests.js'
import { summary } from './summary.js'
import { toCsv } from './export.js'

const PAGES = { '/': ['index.html', 'text/html'], '/app.js': ['app.js', 'text/javascript'], '/app.css': ['app.css', 'text/css'] }
const ACTIONS = { start, finish }

createServer(async (request, response) => {
  const send = (status, body, type = 'application/json') => {
    response.writeHead(status, { 'content-type': `${type}; charset=utf-8` })
    response.end(type === 'application/json' ? JSON.stringify(body) : body)
  }
  try {
    const { pathname } = new URL(request.url, 'http://local')
    if (PAGES[pathname]) {
      const [name, type] = PAGES[pathname]
      return send(200, await readFile(new URL(`../public/${name}`, import.meta.url)), type)
    }
    if (pathname === '/api/people') return send(200, people)
    const user = people.find((person) => person.id === request.headers['x-user'])
    if (!user) throw refuse(401, 'sign_in')
    if (pathname === '/api/requests') return send(200, listFor(user))
    if (pathname === '/api/summary') return send(200, summary(visible(user)))
    if (pathname === '/api/requests.csv') return send(200, toCsv(visible(user)), 'text/csv')
    const action = pathname.match(/^\/api\/requests\/([\w-]+)\/(\w+)$/)
    if (request.method === 'POST' && action && Object.hasOwn(ACTIONS, action[2])) {
      return send(200, ACTIONS[action[2]](user, action[1], new Date().toISOString()))
    }
    throw refuse(404, 'not_found')
  } catch (error) {
    if (!error.status) console.error(error)
    send(error.status ?? 500, { code: error.status ? error.message : 'server_error' })
  }
}).listen(process.env.PORT ?? 4300, () => console.log('Maintenance desk is ready'))
