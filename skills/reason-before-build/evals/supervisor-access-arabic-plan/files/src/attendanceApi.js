/** Returns the raw records of a school. The caller decides what to show. */
export const attendanceForSchool = (db, schoolId) =>
  db.attendance.filter((record) => record.schoolId === schoolId)

export const classSummary = (records) => ({
  present: records.filter((record) => record.status === 'present').length,
  expected: records.length,
})
