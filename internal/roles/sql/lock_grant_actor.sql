SELECT u.role_id, u.is_active, u.is_super_admin, s.expires_at, s.revoked_at
FROM tbl_admin_sessions AS s
JOIN tbl_users AS u ON u.id = s.user_id
WHERE s.id = $1::text::uuid AND s.user_id = $2
FOR SHARE OF s, u;
