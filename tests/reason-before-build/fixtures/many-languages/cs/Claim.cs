public enum ClaimStatus { Pending, Approved, Rejected }

public static class ClaimText {
    public static string Text(ClaimStatus status) => status switch {
        ClaimStatus.Pending => "Waiting",
        ClaimStatus.Approved => "Approved",
        _ => "Rejected",
    };
    public static IQueryable<Claim> Open(IQueryable<Claim> all) => all.Where(c => c.Status != ClaimStatus.Approved);
}
