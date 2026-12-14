SELECT is_active, count(*)
FROM tbl_users
GROUP BY is_active
ORDER BY is_active DESC;
