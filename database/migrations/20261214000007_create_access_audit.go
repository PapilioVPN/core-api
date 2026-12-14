package migrations

import (
	_ "embed"

	"github.com/goravel/framework/contracts/database/db"
	"github.com/goravel/framework/facades"
)

//go:embed sql/create_access_audit_function.sql
var createAuditFunction string

type CreateAccessAudit struct{}

func (CreateAccessAudit) Signature() string { return "20261214000007_create_access_audit" }

func (CreateAccessAudit) Up() error {
	return facades.DB().Transaction(func(tx db.Tx) error {
		for _, sql := range []string{
			`CREATE TABLE audit_events (
				id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
				actor_id bigint,
				actor_username text,
				resource_type text NOT NULL,
				resource_id bigint NOT NULL,
				action text NOT NULL,
				before_data jsonb,
				after_data jsonb,
				created_at timestamptz NOT NULL DEFAULT clock_timestamp()
			)`,
			"CREATE INDEX audit_events_actor_idx ON audit_events(actor_id, id)",
			"CREATE INDEX audit_events_resource_idx ON audit_events(resource_type, resource_id, id)",
			createAuditFunction,
			"CREATE TRIGGER users_audit AFTER INSERT OR UPDATE OR DELETE ON users FOR EACH ROW EXECUTE FUNCTION record_access_audit('user')",
			"CREATE TRIGGER roles_audit AFTER INSERT OR UPDATE OR DELETE ON roles FOR EACH ROW EXECUTE FUNCTION record_access_audit('role')",
			"CREATE TRIGGER scopes_audit AFTER INSERT OR UPDATE OR DELETE ON scopes FOR EACH ROW EXECUTE FUNCTION record_access_audit('scope')",
			"CREATE TRIGGER role_scopes_audit AFTER INSERT OR UPDATE OR DELETE ON role_scopes FOR EACH ROW EXECUTE FUNCTION record_access_audit('role_scope')",
		} {
			if err := tx.Statement(sql); err != nil {
				return err
			}
		}
		return nil
	})
}

func (CreateAccessAudit) Down() error {
	return facades.DB().Transaction(func(tx db.Tx) error {
		for _, sql := range []string{
			"DROP TRIGGER users_audit ON users",
			"DROP TRIGGER roles_audit ON roles",
			"DROP TRIGGER scopes_audit ON scopes",
			"DROP TRIGGER role_scopes_audit ON role_scopes",
			"DROP FUNCTION record_access_audit()",
			"DROP TABLE audit_events",
		} {
			if err := tx.Statement(sql); err != nil {
				return err
			}
		}
		return nil
	})
}
