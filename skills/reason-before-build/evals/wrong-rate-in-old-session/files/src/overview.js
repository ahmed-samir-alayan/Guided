import { overallRate, periods } from './data.js'
import { loadSaved, save } from './saved.js'

const byId = (id) => document.getElementById(id)
const rates = Object.fromEntries(periods.map((period) => [period.id, overallRate(period.teams)]))
const state = loadSaved(localStorage, { period: 'march', rates, note: '' })

const render = () => {
  const period = periods.find((item) => item.id === state.period)
  byId('rate').textContent = `${state.rates[period.id]}%`
  byId('teams').replaceChildren(...period.teams.map((team) => {
    const row = document.createElement('tr')
    row.append(...[team.name, team.resolved, team.eligible].map((text) => Object.assign(document.createElement('td'), { textContent: text })))
    return row
  }))
  save(localStorage, state)
}

byId('period').append(...periods.map((period) => new Option(period.name, period.id)))
byId('period').value = state.period
byId('note').value = state.note
byId('period').addEventListener('change', (event) => { state.period = event.target.value; render() })
byId('note').addEventListener('input', (event) => { state.note = event.target.value; save(localStorage, state) })
render()
