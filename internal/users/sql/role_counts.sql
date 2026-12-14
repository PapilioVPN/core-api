SELECT role_id, count(*)
FROM tbl_users
GROUP BY role_id
ORDER BY (role_id = $1::bigint) DESC NULLS LAST, count(*) DESC, role_id
LIMIT $2;
