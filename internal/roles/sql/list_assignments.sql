SELECT id, role_id, scope_id, permissions, created_at, updated_at
FROM tbl_role_scopes
WHERE role_id = $1 AND ($2::bigint IS NULL OR scope_id = $2)
ORDER BY id
LIMIT $3 OFFSET $4;
