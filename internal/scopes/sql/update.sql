UPDATE tbl_scopes
SET title = coalesce($2::text, title),
    description = CASE WHEN $3::boolean THEN $4::text ELSE description END,
    is_active = coalesce($5::boolean, is_active),
    updated_at = clock_timestamp()
WHERE id = $1
RETURNING id, key, title, description, is_active, created_at, updated_at;
