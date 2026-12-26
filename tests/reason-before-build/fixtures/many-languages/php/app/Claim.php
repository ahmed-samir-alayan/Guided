<?php
enum ClaimStatus: string {
    case Pending = 'pending';
    case Approved = 'approved';
    case Rejected = 'rejected';

    public function label(): string {
        return match ($this) {
            self::Pending => 'Waiting',
            self::Approved => 'Approved',
            self::Rejected => 'Rejected',
        };
    }
}
