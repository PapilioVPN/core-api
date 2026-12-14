DELETE FROM tbl_role_scopes
WHERE role_id = $1 AND scope_id = $2
RETURNING id, role_id, scope_id, permissions, created_at, updated_at;
