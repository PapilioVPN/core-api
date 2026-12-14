SELECT is_active, count(*)
FROM tbl_scopes
GROUP BY is_active
ORDER BY is_active DESC;
