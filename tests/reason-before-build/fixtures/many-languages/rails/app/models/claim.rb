class Claim < ApplicationRecord
  enum :status, { pending: 0, approved: 1, rejected: 2 }
  scope :decided, -> { where(status: [:approved, :rejected]) }
  scope :waiting, -> { where.not(status: :approved) }

  def paid?
    approved?
  end
end
