package migrations

import (
	"github.com/goravel/framework/contracts/database/schema"
	"github.com/goravel/framework/facades"
)

type AddRoleToUsers struct{}

func (AddRoleToUsers) Signature() string { return "20261214000005_add_role_to_users" }

func (AddRoleToUsers) Up() error {
	return facades.Schema().Table("users", func(table schema.Blueprint) {
		table.BigInteger("role_id").Nullable()
		table.Foreign("role_id").References("id").On("roles").RestrictOnDelete()
		table.Index("role_id")
	})
}

func (AddRoleToUsers) Down() error {
	return facades.Schema().Table("users", func(table schema.Blueprint) {
		table.DropForeign("role_id")
		table.DropColumn("role_id")
	})
}
