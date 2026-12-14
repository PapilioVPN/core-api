INSERT INTO tbl_role_scopes (role_id, scope_id, permissions)
SELECT $1::bigint, input.scope_id, input.permissions
FROM unnest($2::bigint[], $3::smallint[]) AS input(scope_id, permissions)
RETURNING id, role_id, scope_id, permissions, created_at, updated_at;
