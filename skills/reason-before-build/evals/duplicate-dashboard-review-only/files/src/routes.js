import { lateOrdersReport } from './lateOrdersReport.js'

export const routes = [
  { path: '/orders', title: 'Orders', roles: ['clerk', 'manager'] },
  { path: '/reports/late', title: 'Late orders', roles: ['manager'], render: lateOrdersReport },
]

// The menu shows Orders. Late orders is reached from the Reports link in the page footer.
export const menu = ['/orders']
