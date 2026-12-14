package audit

import (
	"context"
	_ "embed"
	"encoding/json"

	"github.com/jackc/pgx/v5"
)

//go:embed sql/append.sql
var appendSQL string

type Entry struct {
	ResourceID int64           `json:"resource_id"`
	Details    json.RawMessage `json:"details"`
}

func Append(ctx context.Context, tx pgx.Tx, actorID int64, action, resourceType string, entries []Entry) error {
	payload, err := json.Marshal(entries)
	if err != nil {
		return err
	}
	_, err = tx.Exec(ctx, appendSQL, actorID, action, resourceType, payload)
	return err
}

func Record(ctx context.Context, tx pgx.Tx, actorID int64, action, resourceType string, id int64, details any) error {
	payload, err := json.Marshal(details)
	if err != nil {
		return err
	}
	return Append(ctx, tx, actorID, action, resourceType, []Entry{{ResourceID: id, Details: payload}})
}
