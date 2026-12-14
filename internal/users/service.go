package users

import (
	"context"
	"errors"
	"regexp"
	"strings"

	"github.com/goravel/framework/contracts/hash"
)

var usernamePattern = regexp.MustCompile(`^[a-z0-9][a-z0-9._-]{2,63}$`)

type Service struct {
	repo Postgres
	hash hash.Hash
}

func NewService(repo Postgres, hasher hash.Hash) Service {
	return Service{repo: repo, hash: hasher}
}

func (s Service) CreateSuperAdmin(ctx context.Context, username, password string) (User, error) {
	username = strings.ToLower(strings.TrimSpace(username))
	if !usernamePattern.MatchString(username) {
		return User{}, errors.New("username must be 3 to 64 characters and contain only letters, digits, dots, underscores or hyphens")
	}
	if len(password) < 8 || len(password) > 128 {
		return User{}, errors.New("password must be 8 to 128 bytes")
	}

	digest, err := s.hash.Make(password)
	if err != nil {
		return User{}, err
	}
	user := User{Username: username, PasswordHash: digest, IsActive: true, IsSuperAdmin: true}
	if err := s.repo.Create(ctx, &user); err != nil {
		return User{}, err
	}
	return user, nil
}

func (s Service) FindByUsername(ctx context.Context, username string) (User, error) {
	return s.repo.FindByUsername(ctx, strings.ToLower(strings.TrimSpace(username)))
}

func (s Service) Get(ctx context.Context, id int64) (User, error) {
	return s.repo.Find(ctx, id)
}

func (s Service) AssignRole(ctx context.Context, userID, roleID int64) error {
	return s.repo.AssignRole(ctx, userID, roleID)
}
