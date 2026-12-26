/** Settings shared by a team. Only a team lead may change them. */
export const readTeamSetting = (db, teamId, key) => db.teamSettings[teamId]?.[key]

export const writeTeamSetting = (db, user, key, value) => {
  if (user.role !== 'lead') throw new Error('Only a team lead can change team settings')
  return { ...db, teamSettings: { ...db.teamSettings, [user.teamId]: { ...db.teamSettings[user.teamId], [key]: value } } }
}
