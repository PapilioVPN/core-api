SELECT count(*) FROM tbl_role_scopes
WHERE role_id = $1 AND ($2::bigint IS NULL OR scope_id = $2);
