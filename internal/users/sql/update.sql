UPDATE tbl_users
SET first_name = $2, last_name = $3, username = $4, email = $5,
    role_id = $6, is_active = $7, is_super_admin = $8, updated_at = clock_timestamp()
WHERE id = $1
RETURNING id, first_name, last_name, username, email, role_id, is_active, is_super_admin, created_at, updated_at;
