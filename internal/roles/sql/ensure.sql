INSERT INTO tbl_roles (key, title, description, is_active)
VALUES ($1, $2, $3, $4)
ON CONFLICT (key) DO NOTHING;
