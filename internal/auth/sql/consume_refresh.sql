UPDATE tbl_admin_refresh_tokens SET consumed_at = $2 WHERE digest = $1;
