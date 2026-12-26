enum class ClaimStatus { PENDING, APPROVED, REJECTED }

fun label(status: ClaimStatus) = when (status) {
    ClaimStatus.PENDING -> "Waiting"
    ClaimStatus.APPROVED -> "Approved"
    else -> "Rejected"
}
