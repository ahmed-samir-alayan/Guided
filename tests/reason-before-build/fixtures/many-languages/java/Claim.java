public enum ClaimStatus { PENDING, APPROVED, REJECTED }

class ClaimText {
    static String text(ClaimStatus status) {
        switch (status) {
            case PENDING: return "Waiting";
            case APPROVED: return "Approved";
            case REJECTED: return "Rejected";
        }
        return "";
    }
    static boolean editable(Claim claim) {
        return claim.getStatus() != ClaimStatus.APPROVED;
    }
}
