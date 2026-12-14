INSERT INTO tbl_roles (key, title, description, is_active)
VALUES ($1, $2, $3, $4)
RETURNING id, key, title, description, is_active, created_at, updated_at;
