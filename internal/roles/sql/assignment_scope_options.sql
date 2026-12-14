SELECT s.id, s.key, s.title, s.description, s.is_active, s.created_at, s.updated_at
FROM tbl_role_scopes AS rs
JOIN tbl_scopes AS s ON s.id = rs.scope_id
WHERE rs.role_id = $1
ORDER BY (s.id = $2::bigint) DESC NULLS LAST, s.id
LIMIT $3;
