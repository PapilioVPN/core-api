package migrations

import (
	"github.com/goravel/framework/contracts/database/schema"
	"github.com/goravel/framework/facades"
)

type CreateAuthSessions struct{}

func (CreateAuthSessions) Signature() string { return "20261214000008_create_auth_sessions" }

func (CreateAuthSessions) Up() error {
	return facades.Schema().Create("auth_sessions", func(table schema.Blueprint) {
		table.String("access_key", 64)
		table.String("refresh_hash", 64)
		table.BigInteger("user_id")
		table.TimestampTz("created_at")
		table.TimestampTz("expires_at")
		table.Primary("access_key")
		table.Unique("refresh_hash")
		table.Foreign("user_id").References("id").On("users").CascadeOnDelete()
		table.Index("user_id")
	})
}

func (CreateAuthSessions) Down() error {
	return facades.Schema().DropIfExists("auth_sessions")
}
