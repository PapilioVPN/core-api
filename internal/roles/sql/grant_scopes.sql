SELECT s.id, s.key, s.is_active, coalesce(actor.permissions, 0)::smallint, target.permissions
FROM tbl_scopes AS s
LEFT JOIN tbl_role_scopes AS actor ON actor.scope_id = s.id AND actor.role_id = $1
LEFT JOIN tbl_role_scopes AS target ON target.scope_id = s.id AND target.role_id = $2
WHERE s.key = 'access' OR s.id = ANY($3::bigint[])
ORDER BY s.id
FOR SHARE OF s;
