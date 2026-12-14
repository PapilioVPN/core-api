INSERT INTO tbl_admin_refresh_tokens (digest, session_id) VALUES ($1, $2::text::uuid);
