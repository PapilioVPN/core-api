UPDATE tbl_role_scopes
SET permissions = $3, updated_at = clock_timestamp()
WHERE role_id = $1 AND scope_id = $2
RETURNING id, role_id, scope_id, permissions, created_at, updated_at;
