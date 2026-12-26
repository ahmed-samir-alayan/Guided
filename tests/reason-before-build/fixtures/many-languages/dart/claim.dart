enum ClaimStatus { pending, approved, rejected }

String label(ClaimStatus status) => switch (status) {
      ClaimStatus.pending => 'Waiting',
      ClaimStatus.approved => 'Approved',
      ClaimStatus.rejected => 'Rejected',
    };

bool canEdit(Claim claim) => claim.status != ClaimStatus.approved;
