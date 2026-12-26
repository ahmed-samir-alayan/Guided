import type { Claim } from './types'

export function summary(claims: Claim[]) {
  const approved = claims.filter((c) => c.status === 'approved').length
  const waiting = claims.length - approved - claims.filter((c) => c.status === 'rejected').length
  const open = claims.filter((c) => !c.decidedAt)
  return { approved, waiting, open }
}
