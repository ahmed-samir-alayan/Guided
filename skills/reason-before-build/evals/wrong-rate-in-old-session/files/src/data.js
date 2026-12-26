export const periods = [
  { id: 'march', name: 'March', teams: [{ id: 'A', name: 'Team A', resolved: 1, eligible: 2 }, { id: 'B', name: 'Team B', resolved: 9, eligible: 10 }] },
  { id: 'april', name: 'April', teams: [{ id: 'A', name: 'Team A', resolved: 0, eligible: 0 }, { id: 'B', name: 'Team B', resolved: 0, eligible: 0 }] },
]

/** Overall rate shown at the top of the page, as a whole percent. */
export const overallRate = (teams) => {
  const rates = teams.map((team) => (team.eligible ? team.resolved / team.eligible : 0))
  return Math.round((100 * rates.reduce((sum, rate) => sum + rate, 0)) / rates.length)
}
