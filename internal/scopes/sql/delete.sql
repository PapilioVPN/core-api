DELETE FROM tbl_scopes WHERE id = $1
RETURNING id, key, title, description, is_active, created_at, updated_at;
