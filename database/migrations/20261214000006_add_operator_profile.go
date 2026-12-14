package migrations

import (
	"github.com/goravel/framework/contracts/database/schema"
	"github.com/goravel/framework/facades"
)

type AddOperatorProfile struct{}

func (AddOperatorProfile) Signature() string { return "20261214000006_add_operator_profile" }

func (AddOperatorProfile) Up() error {
	return facades.Schema().Table("users", func(table schema.Blueprint) {
		table.String("first_name", 55).Nullable()
		table.String("last_name", 55).Nullable()
		table.String("email", 254).Nullable()
		table.TimestampTz("sessions_valid_after").Nullable()
	})
}

func (AddOperatorProfile) Down() error {
	return facades.Schema().Table("users", func(table schema.Blueprint) {
		table.DropColumn("first_name", "last_name", "email", "sessions_valid_after")
	})
}
