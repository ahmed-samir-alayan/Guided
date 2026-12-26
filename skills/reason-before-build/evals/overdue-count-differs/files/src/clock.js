export const now = () => (process.env.NOW ? new Date(process.env.NOW) : new Date())

/** Today in the office, as YYYY-MM-DD. */
export const officeDay = (moment = now()) => moment.toLocaleDateString('en-CA', { timeZone: 'Africa/Cairo' })
