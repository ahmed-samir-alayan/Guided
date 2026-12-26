import { attendanceForSchool, classSummary } from './attendanceApi.js'

export const principalPage = ({ db, user }) => {
  if (user.role !== 'principal') return { status: 403 }
  const records = attendanceForSchool(db, user.schoolId)
  return {
    title: 'School attendance',
    summary: classSummary(records),
    absent: records.filter((record) => record.status === 'absent').map((record) => record.studentName),
  }
}
