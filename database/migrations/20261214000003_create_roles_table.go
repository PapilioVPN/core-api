package migrations

import (
	"github.com/goravel/framework/contracts/database/schema"
	"github.com/goravel/framework/facades"
)

type CreateRoles struct{}

func (CreateRoles) Signature() string { return "20261214000003_create_roles_table" }

func (CreateRoles) Up() error {
	return facades.Schema().Create("roles", func(table schema.Blueprint) {
		table.ID()
		table.String("key", 55)
		table.String("title", 55)
		table.Text("description").Nullable()
		table.Boolean("is_active").Default(true)
		table.Unique("key")
	})
}

func (CreateRoles) Down() error {
	return facades.Schema().DropIfExists("roles")
}
