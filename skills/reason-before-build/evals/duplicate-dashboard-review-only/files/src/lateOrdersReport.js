const DAY = 24 * 60 * 60 * 1000

export const lateOrders = (orders, storeId, today) =>
  orders
    .filter((order) => order.storeId === storeId && !order.deliveredOn && new Date(order.promisedOn) < today)
    .map((order) => ({ ...order, daysLate: Math.floor((today - new Date(order.promisedOn)) / DAY) }))
    .sort((a, b) => b.daysLate - a.daysLate)

export const lateOrdersReport = ({ orders, user, today }) => {
  const rows = lateOrders(orders, user.storeId, today)
  return `<h1>Late orders</h1><p>${rows.length} late</p>
<ul>${rows.map((row) => `<li>${row.id}: ${row.daysLate} days <button data-action="contact">Contact customer</button></li>`).join('')}</ul>`
}
