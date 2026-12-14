INSERT INTO tbl_admin_sessions (user_id, expires_at)
VALUES ($1, $2)
RETURNING id::text, user_id, expires_at, revoked_at;
