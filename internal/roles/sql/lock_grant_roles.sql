SELECT id, key, is_active FROM tbl_roles
WHERE id = ANY($1::bigint[])
ORDER BY id
FOR NO KEY UPDATE;
