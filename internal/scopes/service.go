package scopes

import (
	"context"
	"errors"
	"math"
	"regexp"
	"strings"
	"unicode/utf8"
)

var (
	ErrInvalidPage  = errors.New("invalid scope page")
	ErrInvalidKey   = errors.New("invalid scope key")
	ErrInvalidTitle = errors.New("invalid scope title")
	ErrEmptyPatch   = errors.New("at least one scope field is required")
)

var scopeKey = regexp.MustCompile(`^[a-z][a-z0-9-]{0,54}$`)

type Service struct {
	repo Postgres
}

func NewService(repo Postgres) Service {
	return Service{repo: repo}
}

func (s Service) List(ctx context.Context, query ListQuery) (Page, error) {
	if query.Page < 1 || query.PerPage < 1 || query.PerPage > 100 || query.Page-1 > math.MaxInt/query.PerPage {
		return Page{}, ErrInvalidPage
	}
	query.Search = strings.TrimSpace(query.Search)
	return s.repo.List(ctx, query)
}

func (s Service) Get(ctx context.Context, id int64) (Scope, error) {
	return s.repo.Find(ctx, id)
}

func (s Service) Create(ctx context.Context, input CreateInput) (Scope, error) {
	if !scopeKey.MatchString(input.Key) {
		return Scope{}, ErrInvalidKey
	}
	title, err := scopeTitle(input.Title)
	if err != nil {
		return Scope{}, err
	}
	scope := Scope{Key: input.Key, Title: title, Description: input.Description, IsActive: true}
	if input.IsActive != nil {
		scope.IsActive = *input.IsActive
	}
	if err := s.repo.Create(ctx, &scope); err != nil {
		return Scope{}, err
	}
	return scope, nil
}

func (s Service) Update(ctx context.Context, id int64, patch Patch) error {
	if patch.Title == nil && !patch.SetDescription && patch.IsActive == nil {
		return ErrEmptyPatch
	}
	if patch.Title != nil {
		title, err := scopeTitle(*patch.Title)
		if err != nil {
			return err
		}
		patch.Title = &title
	}
	return s.repo.Update(ctx, id, patch)
}

func (s Service) Delete(ctx context.Context, id int64) error {
	return s.repo.Delete(ctx, id)
}

func scopeTitle(value string) (string, error) {
	title := strings.TrimSpace(value)
	if title == "" || utf8.RuneCountInString(title) > 55 {
		return "", ErrInvalidTitle
	}
	return title, nil
}
