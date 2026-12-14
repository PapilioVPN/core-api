UPDATE tbl_users
SET hashed_password = $2, updated_at = clock_timestamp()
WHERE id = $1
RETURNING id, first_name, last_name, username, email, role_id, is_active, is_super_admin, created_at, updated_at;
