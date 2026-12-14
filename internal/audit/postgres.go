package audit

import (
	"context"
	"errors"
	"strconv"

	"github.com/goravel/framework/contracts/database/orm"
	goravelerrors "github.com/goravel/framework/errors"
)

var (
	ErrNotFound    = errors.New("audit event not found")
	ErrUnavailable = errors.New("audit database is unavailable")
)

type actorKey struct{}
type actor struct {
	id       int64
	username string
}

func WithActor(ctx context.Context, id int64, username string) context.Context {
	return context.WithValue(ctx, actorKey{}, actor{id: id, username: username})
}

// Transaction records the verified actor for PostgreSQL audit triggers on this transaction.
func Transaction(ctx context.Context, db orm.Orm, operation func(orm.Query) error) error {
	if db == nil {
		return ErrUnavailable
	}
	who, ok := ctx.Value(actorKey{}).(actor)
	return db.WithContext(ctx).Transaction(func(tx orm.Query) error {
		if ok {
			_, err := tx.Exec("SELECT set_config('papilio.actor_id', ?, true), set_config('papilio.actor_username', ?, true)",
				strconv.FormatInt(who.id, 10), who.username)
			if err != nil {
				return err
			}
		}
		return operation(tx)
	})
}

type Postgres struct {
	db orm.Orm
}

func NewPostgres(db orm.Orm) Postgres {
	return Postgres{db: db}
}

func (p Postgres) List(ctx context.Context, input ListQuery) (Page, error) {
	if p.db == nil {
		return Page{}, ErrUnavailable
	}
	query := p.db.WithContext(ctx).Query().Model(&Event{}).OrderByDesc("id")
	if input.ActorID != nil {
		query = query.Where("actor_id", *input.ActorID)
	}
	if input.ResourceType != "" {
		query = query.Where("resource_type", input.ResourceType)
	}
	if input.ResourceID != nil {
		query = query.Where("resource_id", *input.ResourceID)
	}
	if input.Action != "" {
		query = query.Where("action", input.Action)
	}
	if input.From != nil {
		query = query.Where("created_at >= ?", *input.From)
	}
	if input.Until != nil {
		query = query.Where("created_at <= ?", *input.Until)
	}
	page := Page{Items: []Event{}}
	err := query.Paginate(input.Page, input.PerPage, &page.Items, &page.Total)
	return page, err
}

func (p Postgres) Find(ctx context.Context, id int64) (Event, error) {
	var event Event
	if p.db == nil {
		return event, ErrUnavailable
	}
	err := p.db.WithContext(ctx).Query().Where("id", id).FirstOrFail(&event)
	if errors.Is(err, goravelerrors.OrmRecordNotFound) {
		return event, ErrNotFound
	}
	return event, err
}

func (p Postgres) Insert(ctx context.Context, event *Event) error {
	if p.db == nil {
		return ErrUnavailable
	}
	return p.db.WithContext(ctx).Query().Create(event)
}
