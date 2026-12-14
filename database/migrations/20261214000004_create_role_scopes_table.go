package migrations

import (
	"github.com/goravel/framework/contracts/database/db"
	"github.com/goravel/framework/facades"
)

type CreateRoleScopes struct{}

func (CreateRoleScopes) Signature() string { return "20261214000004_create_role_scopes_table" }

func (CreateRoleScopes) Up() error {
	return facades.DB().Transaction(func(tx db.Tx) error {
		err := tx.Statement(`CREATE TABLE role_scopes (
			role_id bigint NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
			scope_id bigint NOT NULL REFERENCES scopes(id) ON DELETE RESTRICT,
			permissions smallint NOT NULL CHECK (permissions BETWEEN 1 AND 15),
			PRIMARY KEY (role_id, scope_id)
		)`)
		if err != nil {
			return err
		}
		return tx.Statement("CREATE INDEX role_scopes_scope_id_index ON role_scopes(scope_id)")
	})
}

func (CreateRoleScopes) Down() error {
	return facades.Schema().DropIfExists("role_scopes")
}
