package migrations

import (
	"github.com/goravel/framework/contracts/database/schema"
	"github.com/goravel/framework/facades"
)

type CreateScopes struct{}

func (CreateScopes) Signature() string { return "20261214000002_create_scopes_table" }

func (CreateScopes) Up() error {
	return facades.Schema().Create("scopes", func(table schema.Blueprint) {
		table.ID()
		table.String("key", 55)
		table.String("title", 55)
		table.Text("description").Nullable()
		table.Boolean("is_active").Default(true)
		table.Unique("key")
	})
}

func (CreateScopes) Down() error {
	return facades.Schema().DropIfExists("scopes")
}
