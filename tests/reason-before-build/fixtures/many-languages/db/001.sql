CREATE TABLE claims (
  id uuid PRIMARY KEY,
  status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
  decided_at timestamptz
);
CREATE VIEW claims_open AS SELECT * FROM claims WHERE status NOT IN ('approved', 'rejected');
