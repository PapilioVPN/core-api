SELECT count(*) FROM tbl_users
WHERE is_super_admin AND is_active AND hashed_password IS NOT NULL;
