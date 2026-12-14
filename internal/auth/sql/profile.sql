SELECT u.id, u.username, u.first_name, u.last_name, u.email, u.role_id,
       u.is_super_admin, u.is_active, r.is_active, s.expires_at, s.revoked_at,
       coalesce((
           SELECT jsonb_object_agg(sc.key, rs.permissions)
           FROM tbl_role_scopes AS rs
           JOIN tbl_scopes AS sc ON sc.id = rs.scope_id
           WHERE rs.role_id = r.id AND sc.is_active
       ), '{}'::jsonb) AS scopes
FROM tbl_admin_sessions AS s
JOIN tbl_users AS u ON u.id = s.user_id
JOIN tbl_roles AS r ON r.id = u.role_id
WHERE s.id = $1::text::uuid AND s.user_id = $2;
