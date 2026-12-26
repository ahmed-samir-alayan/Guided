import { createServer } from 'node:http'
import { readFile } from 'node:fs/promises'

const FILES = { '/': 'index.html', '/src/overview.js': 'src/overview.js', '/src/data.js': 'src/data.js', '/src/saved.js': 'src/saved.js' }

createServer(async (request, response) => {
  const name = FILES[new URL(request.url, 'http://local').pathname]
  if (!name) return response.writeHead(404).end()
  response.writeHead(200, { 'content-type': name.endsWith('.js') ? 'text/javascript' : 'text/html; charset=utf-8' })
  return response.end(await readFile(new URL(name, import.meta.url)))
}).listen(process.env.PORT ?? 4174, () => console.log('Support overview is ready'))
