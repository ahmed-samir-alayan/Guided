<?php
class ClaimController {
    public function store(Request $request) {
        $request->validate(['status' => 'required|in:pending,approved,rejected']);
        return Claim::whereNotIn('status', ['approved', 'rejected'])->get();
    }
}
