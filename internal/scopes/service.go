package scopes

import (
	"context"
	"fmt"

	"github.com/PapilioVPN/core-api/internal/auth"
	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/paging"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

type Service struct {
	repo *Repository
	pool *pgxpool.Pool
}

func NewService(pool *pgxpool.Pool) *Service {
	return &Service{repo: NewRepository(pool), pool: pool}
}

type ResultPage struct {
	Items        []Scope
	Pager        paging.Metadata
	ActiveCounts []ActiveCount
}

func (s *Service) Get(ctx context.Context, actor identity.Actor, id int64) (Scope, error) {
	if err := actor.RequireAccess(identity.Read); err != nil {
		return Scope{}, err
	}
	return s.repo.Get(ctx, id)
}

func (s *Service) List(ctx context.Context, actor identity.Actor, filter Filter, page paging.Request) (ResultPage, error) {
	if err := actor.RequireAccess(identity.Read); err != nil {
		return ResultPage{}, err
	}
	if err := page.Validate(); err != nil {
		return ResultPage{}, err
	}
	records, err := s.repo.Search(ctx, filter, page)
	if err != nil {
		return ResultPage{}, fmt.Errorf("search scopes: %w", err)
	}
	total, err := s.repo.Count(ctx, filter)
	if err != nil {
		return ResultPage{}, fmt.Errorf("count scopes: %w", err)
	}
	active, err := s.repo.ActiveCounts(ctx)
	if err != nil {
		return ResultPage{}, fmt.Errorf("read scope active counts: %w", err)
	}
	return ResultPage{Items: records, Pager: page.Metadata(total), ActiveCounts: active}, nil
}

func (s *Service) Create(ctx context.Context, actor identity.Actor, in CreateInput) (Scope, error) {
	if err := actor.RequireAccess(identity.Create); err != nil {
		return Scope{}, err
	}
	return s.repo.Create(ctx, in)
}

func (s *Service) Update(ctx context.Context, actor identity.Actor, id int64, in UpdateInput) (Scope, error) {
	if err := actor.RequireAccess(identity.Update); err != nil {
		return Scope{}, err
	}
	if in.Title == nil && !in.SetDescription && in.IsActive == nil {
		return Scope{}, ErrEmptyEdit
	}
	if in.IsActive == nil {
		return s.repo.Update(ctx, id, in)
	}
	var scope Scope
	err := pgx.BeginTxFunc(ctx, s.pool, pgx.TxOptions{IsoLevel: pgx.Serializable}, func(tx pgx.Tx) error {
		repo := NewRepository(tx)
		before, err := repo.Get(ctx, id)
		if err != nil {
			return err
		}
		if before.IsActive != *in.IsActive {
			assigned, err := repo.hasGrants(ctx, id)
			if err != nil {
				return err
			}
			if assigned {
				current, err := auth.NewRepository(tx).SessionActor(ctx, actor)
				if err != nil {
					return err
				}
				if err := current.RequireAccess(identity.Update); err != nil {
					return err
				}
				if !current.SuperAdmin {
					return identity.ErrForbidden
				}
			}
		}
		scope, err = repo.Update(ctx, id, in)
		return err
	})
	if err != nil {
		return Scope{}, err
	}
	return scope, nil
}

func (s *Service) Delete(ctx context.Context, actor identity.Actor, id int64) (Scope, error) {
	if err := actor.RequireAccess(identity.Delete); err != nil {
		return Scope{}, err
	}
	return s.repo.Delete(ctx, id)
}
