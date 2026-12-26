import { PAGE_SIZE } from './config.js'

export const ordersPage = (orders, page = 1) => {
  const start = (page - 1) * PAGE_SIZE.orders
  return { rows: orders.slice(start, start + PAGE_SIZE.orders), pages: Math.ceil(orders.length / PAGE_SIZE.orders) }
}
