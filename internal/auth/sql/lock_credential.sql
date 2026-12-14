SELECT u.id, u.hashed_password, u.is_active, r.is_active, u.is_super_admin
FROM tbl_users AS u
JOIN tbl_roles AS r ON r.id = u.role_id
WHERE u.id = $1
FOR SHARE OF u, r;
