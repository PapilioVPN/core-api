package auth

import (
	"context"
	_ "embed"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
)

type database interface {
	Begin(context.Context) (pgx.Tx, error)
	QueryRow(context.Context, string, ...any) pgx.Row
	Exec(context.Context, string, ...any) (pgconn.CommandTag, error)
}

type Repository struct {
	db database
}

func NewRepository(db database) *Repository {
	return &Repository{db: db}
}

var (
	//go:embed sql/create_session.sql
	createSessionSQL string
	//go:embed sql/create_refresh.sql
	createRefreshSQL string
	//go:embed sql/consume_refresh.sql
	consumeRefreshSQL string
	//go:embed sql/revoke_session.sql
	revokeSessionSQL string
)

func (r *Repository) createSession(ctx context.Context, userID int64, expiry time.Time) (session, error) {
	var s session
	err := r.db.QueryRow(ctx, createSessionSQL, userID, expiry).Scan(&s.ID, &s.UserID, &s.ExpiresAt, &s.RevokedAt)
	return s, err
}

func (r *Repository) createRefresh(ctx context.Context, digest []byte, sessionID string) error {
	_, err := r.db.Exec(ctx, createRefreshSQL, digest, sessionID)
	return err
}

func (r *Repository) consumeRefresh(ctx context.Context, digest []byte, at time.Time) error {
	_, err := r.db.Exec(ctx, consumeRefreshSQL, digest, at)
	return err
}

func (r *Repository) revokeSession(ctx context.Context, id string, at time.Time) error {
	_, err := r.db.Exec(ctx, revokeSessionSQL, id, at)
	return err
}
