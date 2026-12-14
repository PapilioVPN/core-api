INSERT INTO tbl_role_scopes (role_id, scope_id, permissions)
VALUES ($1, $2, $3)
RETURNING id, role_id, scope_id, permissions, created_at, updated_at;
