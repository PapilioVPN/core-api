package roles

import (
	"context"
	"fmt"

	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/paging"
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
	Items        []Details
	Pager        paging.Metadata
	ActiveCounts []ActiveCount
}

func (s *Service) Get(ctx context.Context, actor identity.Actor, id int64) (Details, error) {
	if err := actor.RequireAccess(identity.Read); err != nil {
		return Details{}, err
	}

	record, err := s.repo.Get(ctx, id)
	if err != nil {
		return Details{}, err
	}
	permissions, err := s.repo.ScopePermissions(ctx, []int64{id})
	if err != nil {
		return Details{}, fmt.Errorf("read role scopes: %w", err)
	}
	return roleDetails(record, permissions[id]), nil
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
		return ResultPage{}, fmt.Errorf("search roles: %w", err)
	}
	total, err := s.repo.Count(ctx, filter)
	if err != nil {
		return ResultPage{}, fmt.Errorf("count roles: %w", err)
	}
	active, err := s.repo.ActiveCounts(ctx)
	if err != nil {
		return ResultPage{}, fmt.Errorf("read role active counts: %w", err)
	}

	ids := make([]int64, 0, len(records))
	for _, record := range records {
		ids = append(ids, record.ID)
	}
	permissions, err := s.repo.ScopePermissions(ctx, ids)
	if err != nil {
		return ResultPage{}, fmt.Errorf("read role scopes: %w", err)
	}

	items := make([]Details, 0, len(records))
	for _, record := range records {
		items = append(items, roleDetails(record, permissions[record.ID]))
	}
	return ResultPage{Items: items, Pager: page.Metadata(total), ActiveCounts: active}, nil
}

func (s *Service) Summaries(ctx context.Context, actor identity.Actor, ids []int64) ([]Role, error) {
	if err := actor.RequireAccess(identity.Read); err != nil {
		return nil, err
	}
	return s.repo.ByIDs(ctx, ids)
}

func roleDetails(record Role, scopes []ScopePermission) Details {
	if scopes == nil {
		scopes = []ScopePermission{}
	}
	return Details{Role: record, Scopes: scopes}
}
