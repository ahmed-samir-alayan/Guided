/** Settings that belong to one person. */
export const readPreference = (db, userId, key) => db.preferences[userId]?.[key]

export const writePreference = (db, userId, key, value) => ({
  ...db,
  preferences: { ...db.preferences, [userId]: { ...db.preferences[userId], [key]: value } },
})
