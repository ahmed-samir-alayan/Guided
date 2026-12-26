export const createStore = () => ({
  people: [
    { id: 'sara', name: 'Sara Nabil', role: 'staff', managerId: 'omar' },
    { id: 'youssef', name: 'Youssef Adel', role: 'staff', managerId: 'laila' },
    { id: 'omar', name: 'Omar Fathy', role: 'manager', managerId: 'laila' },
    { id: 'laila', name: 'Laila Hamdy', role: 'manager', managerId: null },
    { id: 'hany', name: 'Hany Aziz', role: 'director', managerId: null },
  ],
  leaveRequests: [
    { id: 'L-1', ownerId: 'sara', from: '2026-03-02', to: '2026-03-04', status: 'waiting', reviewedBy: null, reason: null },
    { id: 'L-2', ownerId: 'youssef', from: '2026-03-10', to: '2026-03-10', status: 'approved', reviewedBy: 'laila', reason: null },
  ],
  claims: [
    { id: 'C-1', ownerId: 'sara', title: 'Taxi to client site', amount: 180, status: 'submitted' },
    { id: 'C-2', ownerId: 'youssef', title: 'Printer paper', amount: 95, status: 'submitted' },
    { id: 'C-3', ownerId: 'omar', title: 'Team lunch', amount: 420, status: 'submitted' },
  ],
})
