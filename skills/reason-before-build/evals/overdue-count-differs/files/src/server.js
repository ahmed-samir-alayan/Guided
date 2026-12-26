import { createServer } from 'node:http'
import { loans, overdueList, overview } from './loans.js'

const escape = (text) => String(text).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`)
const page = (title, body) => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${title}</title><style>body{font:16px/1.5 system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem}td,th{text-align:start;padding:.4rem .8rem .4rem 0}</style></head>
<body><nav><a href="/">Overview</a> · <a href="/overdue">Overdue</a></nav><h1>${title}</h1>${body}</body></html>`

createServer((request, response) => {
  const items = loans()
  response.setHeader('content-type', 'text/html; charset=utf-8')
  if (request.url === '/') {
    const { out, overdue, returned } = overview(items)
    return response.end(page('Overview', `<p>Out now: ${out}</p><p>Overdue: <a href="/overdue">${overdue}</a></p><p>Returned: ${returned}</p>`))
  }
  if (request.url === '/overdue') {
    const rows = overdueList(items).map((loan) => `<tr><td>${escape(loan.item)}</td><td>${escape(loan.person)}</td><td>${loan.dueOn}</td></tr>`).join('')
    return response.end(page('Overdue', rows ? `<table><tr><th>Item</th><th>Person</th><th>Due</th></tr>${rows}</table>` : '<p>Nothing is overdue.</p>'))
  }
  response.statusCode = 404
  response.end(page('Not found', '<p>This page does not exist.</p>'))
}).listen(process.env.PORT ?? 4400, () => console.log('Equipment loans is ready'))
