SELECT id, key, title, description, is_active, created_at, updated_at
FROM tbl_scopes
WHERE id = ANY($1::bigint[])
ORDER BY id;
