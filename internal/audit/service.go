package audit

import (
	"context"
	"errors"
	"math"
)

var ErrInvalidQuery = errors.New("invalid audit filter")

type Service struct {
	repo Postgres
}

func NewService(repo Postgres) Service {
	return Service{repo: repo}
}

func (s Service) List(ctx context.Context, input ListQuery) (Page, error) {
	if input.Page < 1 || input.PerPage < 1 || input.PerPage > 100 ||
		input.Page-1 > math.MaxInt/input.PerPage || input.ActorID != nil && *input.ActorID < 1 ||
		input.ResourceID != nil && *input.ResourceID < 1 ||
		input.From != nil && input.Until != nil && input.From.After(*input.Until) {
		return Page{}, ErrInvalidQuery
	}
	return s.repo.List(ctx, input)
}

func (s Service) Get(ctx context.Context, id int64) (Event, error) {
	return s.repo.Find(ctx, id)
}

func (s Service) RecordLogin(ctx context.Context, id int64, username string) error {
	return s.repo.Insert(ctx, &Event{
		ActorID: &id, ActorUsername: &username,
		ResourceType: "user", ResourceID: id, Action: "login",
	})
}
