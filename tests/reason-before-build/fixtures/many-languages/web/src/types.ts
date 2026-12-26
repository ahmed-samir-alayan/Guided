export type ClaimStatus = 'pending' | 'approved' | 'rejected'

export interface Claim {
  id: string
  status: ClaimStatus
  decidedAt: string | null
}
