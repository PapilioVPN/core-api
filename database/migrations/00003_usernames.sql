-- +goose Up
ALTER TABLE tbl_users ADD COLUMN username varchar(64);
UPDATE tbl_users SET username = 'operator-' || id;
ALTER TABLE tbl_users ALTER COLUMN username SET NOT NULL;
ALTER TABLE tbl_users ADD CONSTRAINT tbl_users_username_key UNIQUE (username);
ALTER TABLE tbl_users ADD CONSTRAINT tbl_users_username_check
    CHECK (username ~ '^[a-z0-9][a-z0-9._-]{2,63}$');
ALTER TABLE tbl_users ALTER COLUMN mobile DROP NOT NULL;

-- +goose Down
ALTER TABLE tbl_users ALTER COLUMN mobile SET NOT NULL;
ALTER TABLE tbl_users DROP COLUMN username;
