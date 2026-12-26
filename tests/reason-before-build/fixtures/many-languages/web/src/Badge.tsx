const COLORS: Record<string, string> = {
  pending: 'amber',
  approved: 'green',
  rejected: 'red',
}

export function Badge({ claim }) {
  return <span className={`badge badge-${claim.status}`} style={{ color: COLORS[claim.status] }}>{claim.status === 'approved' ? 'Approved' : 'Waiting'}</span>
}

export function Menu({ isOpen }) {
  return isOpen ? <dialog open /> : null
}
