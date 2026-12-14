UPDATE tbl_admin_sessions SET revoked_at = $2 WHERE id = $1::text::uuid;
