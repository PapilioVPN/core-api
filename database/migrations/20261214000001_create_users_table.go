package migrations

import (
	"github.com/goravel/framework/contracts/database/schema"
	"github.com/goravel/framework/facades"
)

type CreateUsers struct{}

func (CreateUsers) Signature() string { return "20261214000001_create_users_table" }

func (CreateUsers) Up() error {
	return facades.Schema().Create("users", func(table schema.Blueprint) {
		table.ID()
		table.String("username", 64)
		table.Text("password_hash")
		table.Boolean("is_active").Default(true)
		table.Boolean("is_super_admin").Default(false)
		table.Unique("username")
	})
}

func (CreateUsers) Down() error {
	return facades.Schema().DropIfExists("users")
}
