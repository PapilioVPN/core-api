UPDATE tbl_role_scopes AS assignment
SET permissions = input.permissions, updated_at = clock_timestamp()
FROM unnest($2::bigint[], $3::smallint[]) AS input(scope_id, permissions)
WHERE assignment.role_id = $1 AND assignment.scope_id = input.scope_id
RETURNING assignment.id, assignment.role_id, assignment.scope_id,
          assignment.permissions, assignment.created_at, assignment.updated_at;
