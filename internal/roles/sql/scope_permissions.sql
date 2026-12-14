SELECT rs.role_id, s.id, s.key, s.title, s.is_active, rs.permissions
FROM tbl_role_scopes AS rs
JOIN tbl_scopes AS s ON s.id = rs.scope_id
WHERE rs.role_id = ANY($1::bigint[])
ORDER BY rs.role_id, s.id;
