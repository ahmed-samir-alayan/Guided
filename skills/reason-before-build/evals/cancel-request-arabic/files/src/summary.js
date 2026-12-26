const DAY = 86_400_000

export const summary = (items) => {
  const done = items.filter((item) => item.closedAt)
  const days = done.map((item) => (Date.parse(item.closedAt) - Date.parse(item.createdAt)) / DAY)
  return {
    total: items.length,
    open: items.length - done.length,
    done: done.length,
    averageDays: done.length ? Math.round((days.reduce((a, b) => a + b, 0) / done.length) * 10) / 10 : null,
  }
}
