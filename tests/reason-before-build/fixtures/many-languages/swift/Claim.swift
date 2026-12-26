enum ClaimStatus: String, Codable {
    case pending, approved, rejected
}

struct Claim: Codable {
    let status: ClaimStatus
    var color: Color {
        switch status {
        case .approved: return .green
        case .rejected: return .red
        default: return .orange
        }
    }
    var canEdit: Bool { status != .approved }
}
