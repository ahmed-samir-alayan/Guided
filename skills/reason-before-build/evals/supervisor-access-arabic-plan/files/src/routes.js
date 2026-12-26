import { principalPage } from './principalPage.js'

export const routes = {
  '/teacher': { title: 'My classes', role: 'teacher' },
  '/school': { title: 'School attendance', role: 'principal', page: principalPage },
}
