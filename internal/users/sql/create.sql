INSERT INTO tbl_users
    (first_name, last_name, username, email, role_id, is_active, is_super_admin, hashed_password)
VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
RETURNING id, first_name, last_name, username, email, role_id, is_active, is_super_admin, created_at, updated_at;
