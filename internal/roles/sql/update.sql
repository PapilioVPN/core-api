UPDATE tbl_roles
SET title = $2, description = $3, is_active = $4, updated_at = clock_timestamp()
WHERE id = $1
RETURNING id, key, title, description, is_active, created_at, updated_at;
