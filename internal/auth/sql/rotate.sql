UPDATE auth_sessions AS session
SET access_key = ?, refresh_hash = ?
FROM users
WHERE session.refresh_hash = ?
  AND session.expires_at > statement_timestamp()
  AND session.user_id = users.id
  AND users.is_active
  AND (users.sessions_valid_after IS NULL OR users.sessions_valid_after <= session.created_at)
RETURNING session.expires_at
