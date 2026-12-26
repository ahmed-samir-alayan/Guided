export const FILTER_FIELDS = ['status', 'channel', 'assignee']

export const applyFilter = (tickets, filter) =>
  tickets.filter((ticket) => FILTER_FIELDS.every((field) => !filter[field] || ticket[field] === filter[field]))
