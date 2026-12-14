SELECT s.id::text, s.user_id, s.expires_at, s.revoked_at, t.consumed_at,
       u.is_active, r.is_active, u.is_super_admin
FROM tbl_admin_refresh_tokens AS t
JOIN tbl_admin_sessions AS s ON s.id = t.session_id
JOIN tbl_users AS u ON u.id = s.user_id
JOIN tbl_roles AS r ON r.id = u.role_id
WHERE t.digest = $1
FOR UPDATE OF s, t;
