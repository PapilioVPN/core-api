-- +goose Up
CREATE TABLE tbl_admin_sessions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id bigint NOT NULL REFERENCES tbl_users(id) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz
);
CREATE INDEX tbl_admin_sessions_user_id_idx ON tbl_admin_sessions (user_id);
CREATE INDEX tbl_admin_sessions_expires_at_idx ON tbl_admin_sessions (expires_at);

CREATE TABLE tbl_admin_refresh_tokens (
    digest bytea PRIMARY KEY CHECK (octet_length(digest) = 32),
    session_id uuid NOT NULL REFERENCES tbl_admin_sessions(id) ON DELETE CASCADE,
    consumed_at timestamptz
);
CREATE INDEX tbl_admin_refresh_tokens_session_id_idx ON tbl_admin_refresh_tokens (session_id);

-- +goose Down
DROP TABLE tbl_admin_refresh_tokens;
DROP TABLE tbl_admin_sessions;
