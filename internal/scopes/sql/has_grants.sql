SELECT EXISTS (
    SELECT 1 FROM tbl_role_scopes WHERE scope_id = $1 AND permissions <> 0
);
