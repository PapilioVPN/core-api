package users

import (
	"context"
	"fmt"

	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/paging"
	"github.com/PapilioVPN/core-api/internal/roles"
	"github.com/jackc/pgx/v5/pgxpool"
)

const maxRoleSuggestions = 5

type Service struct {
	repo   *Repository
	roles  *roles.Service
	pool   *pgxpool.Pool
	hasher passwordHasher
}

func NewService(pool *pgxpool.Pool, roleService *roles.Service, hasher passwordHasher) *Service {
	return &Service{repo: NewRepository(pool), pool: pool, roles: roleService, hasher: hasher}
}

type ResultPage struct {
	Items        []User
	Pager        paging.Metadata
	ActiveCounts []ActiveCount
	RoleOptions  []RoleOption
	Roles        []roles.Role
}

type RoleOption struct {
	ID    int64
	Title string
	Count int64
}

func (s *Service) Get(ctx context.Context, actor identity.Actor, id int64) (User, error) {
	if err := actor.RequireAccess(identity.Read); err != nil {
		return User{}, err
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

	items, err := s.repo.Search(ctx, filter, page)
	if err != nil {
		return ResultPage{}, fmt.Errorf("search users: %w", err)
	}
	total, err := s.repo.Count(ctx, filter)
	if err != nil {
		return ResultPage{}, fmt.Errorf("count users: %w", err)
	}
	active, err := s.repo.ActiveCounts(ctx)
	if err != nil {
		return ResultPage{}, fmt.Errorf("read user active counts: %w", err)
	}
	related, options, err := s.roleMetadata(ctx, actor, items, filter.RoleID)
	if err != nil {
		return ResultPage{}, err
	}
	return ResultPage{
		Items: items, Pager: page.Metadata(total), ActiveCounts: active,
		Roles: related, RoleOptions: options,
	}, nil
}

func (s *Service) roleMetadata(ctx context.Context, actor identity.Actor, items []User, selected *int64) ([]roles.Role, []RoleOption, error) {
	limit := maxRoleSuggestions
	if selected != nil {
		limit++
	}
	counts, err := s.repo.RoleCounts(ctx, selected, limit)
	if err != nil {
		return nil, nil, fmt.Errorf("read user role counts: %w", err)
	}
	var selectedCount int64
	if selected != nil && len(counts) > 0 && counts[0].RoleID == *selected {
		selectedCount = counts[0].Count
		counts = counts[1:]
	}
	counts = counts[:min(len(counts), maxRoleSuggestions)]

	ids := make([]int64, 0, len(items)+len(counts)+1)
	for _, item := range items {
		ids = append(ids, item.RoleID)
	}
	for _, count := range counts {
		ids = append(ids, count.RoleID)
	}
	if selected != nil {
		ids = append(ids, *selected)
	}

	related, err := s.roles.Summaries(ctx, actor, ids)
	if err != nil {
		return nil, nil, fmt.Errorf("read related roles: %w", err)
	}
	titles := make(map[int64]string, len(related))
	for _, role := range related {
		titles[role.ID] = role.Title
	}

	options := make([]RoleOption, 0, limit)
	if selected != nil {
		if title, ok := titles[*selected]; ok {
			options = append(options, RoleOption{ID: *selected, Title: title, Count: selectedCount})
		}
	}
	for _, count := range counts {
		if title, ok := titles[count.RoleID]; ok {
			options = append(options, RoleOption{ID: count.RoleID, Title: title, Count: count.Count})
		}
	}
	return related, options, nil
}
