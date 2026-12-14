package users

import (
	"context"
	"errors"
	"math"
	"net/mail"
	"regexp"
	"slices"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/goravel/framework/contracts/hash"
)

var (
	ErrInvalidInput = errors.New("invalid operator fields")
	ErrLastAdmin    = errors.New("at least one active super administrator is required")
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
	if !ValidPassword(password) {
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
	if userID < 1 || roleID < 1 {
		return ErrInvalidInput
	}
	return s.repo.Transaction(ctx, func(repo Postgres) error {
		return repo.AssignRole(ctx, userID, roleID)
	})
}

func (s Service) List(ctx context.Context, query ListQuery) (Page, error) {
	if query.Page < 1 || query.PerPage < 1 || query.PerPage > 100 || query.Page-1 > math.MaxInt/query.PerPage ||
		query.RoleID != nil && *query.RoleID < 1 || utf8.RuneCountInString(query.Search) > 255 {
		return Page{}, ErrInvalidInput
	}
	query.Search = strings.TrimSpace(query.Search)
	return s.repo.List(ctx, query)
}

func (s Service) Create(ctx context.Context, input CreateInput) (User, error) {
	username := strings.ToLower(strings.TrimSpace(input.Username))
	if !usernamePattern.MatchString(username) || !ValidPassword(input.Password) ||
		!validProfile(input.FirstName, input.LastName, input.Email) || input.RoleID != nil && *input.RoleID <= 0 {
		return User{}, ErrInvalidInput
	}
	digest, err := s.hash.Make(input.Password)
	if err != nil {
		return User{}, err
	}
	user := User{
		Username: username, PasswordHash: digest, IsActive: true, RoleID: input.RoleID,
		FirstName: trimmed(input.FirstName), LastName: trimmed(input.LastName), Email: trimmed(input.Email),
	}
	if input.IsActive != nil {
		user.IsActive = *input.IsActive
	}
	err = s.repo.Transaction(ctx, func(repo Postgres) error {
		if user.RoleID != nil {
			if err := repo.RequireActiveRole(ctx, *user.RoleID); err != nil {
				return err
			}
		}
		return repo.Create(ctx, &user)
	})
	return user, err
}

func (s Service) Update(ctx context.Context, id int64, patch Patch) (User, error) {
	if patch.Username == nil && !patch.SetFirstName && !patch.SetLastName && !patch.SetEmail && patch.IsActive == nil {
		return User{}, ErrInvalidInput
	}
	if !validProfile(patch.FirstName, patch.LastName, patch.Email) {
		return User{}, ErrInvalidInput
	}
	if patch.Username != nil {
		username := strings.ToLower(strings.TrimSpace(*patch.Username))
		if !usernamePattern.MatchString(username) {
			return User{}, ErrInvalidInput
		}
		patch.Username = &username
	}
	patch.FirstName, patch.LastName, patch.Email = trimmed(patch.FirstName), trimmed(patch.LastName), trimmed(patch.Email)

	var user User
	err := s.repo.Transaction(ctx, func(repo Postgres) error {
		var cutoff *time.Time
		if patch.IsActive != nil && !*patch.IsActive {
			if err := protectAdmin(ctx, repo, []int64{id}); err != nil {
				return err
			}
			next := NextSessionCutoff()
			cutoff = &next
		}
		if err := repo.Update(ctx, id, patch, cutoff); err != nil {
			return err
		}
		var err error
		user, err = repo.Find(ctx, id)
		return err
	})
	return user, err
}

func (s Service) SetBatchActive(ctx context.Context, ids []int64, active bool) error {
	ids, err := batchIDs(ids)
	if err != nil {
		return err
	}
	return s.repo.Transaction(ctx, func(repo Postgres) error {
		var cutoff *time.Time
		if !active {
			if err := protectAdmin(ctx, repo, ids); err != nil {
				return err
			}
			next := NextSessionCutoff()
			cutoff = &next
		}
		return repo.SetActive(ctx, ids, active, cutoff)
	})
}

func (s Service) Delete(ctx context.Context, id int64) error {
	if id < 1 {
		return ErrInvalidInput
	}
	return s.deleteUsers(ctx, []int64{id})
}

func (s Service) DeleteBatch(ctx context.Context, ids []int64) error {
	ids, err := batchIDs(ids)
	if err != nil {
		return err
	}
	return s.deleteUsers(ctx, ids)
}

func (s Service) deleteUsers(ctx context.Context, ids []int64) error {
	return s.repo.Transaction(ctx, func(repo Postgres) error {
		if err := protectAdmin(ctx, repo, ids); err != nil {
			return err
		}
		return repo.Delete(ctx, ids)
	})
}

func protectAdmin(ctx context.Context, repo Postgres, ids []int64) error {
	if err := repo.LockAdminChanges(ctx); err != nil {
		return err
	}
	admins, err := repo.ActiveAdmins(ctx)
	if err != nil {
		return err
	}
	if len(admins) == 0 {
		return nil
	}
	for _, id := range admins {
		if _, found := slices.BinarySearch(ids, id); !found {
			return nil
		}
	}
	return ErrLastAdmin
}

func batchIDs(input []int64) ([]int64, error) {
	if len(input) < 1 || len(input) > 100 {
		return nil, ErrInvalidInput
	}
	ids := slices.Clone(input)
	slices.Sort(ids)
	for i, id := range ids {
		if id <= 0 || i > 0 && ids[i-1] == id {
			return nil, ErrInvalidInput
		}
	}
	return ids, nil
}

func ValidPassword(value string) bool { return len(value) >= 8 && len(value) <= 128 }

func validProfile(first, last, email *string) bool {
	for _, name := range []*string{first, last} {
		if name != nil && utf8.RuneCountInString(strings.TrimSpace(*name)) > 55 {
			return false
		}
	}
	if email := trimmed(email); email != nil {
		address, err := mail.ParseAddress(*email)
		return err == nil && address.Address == *email && len(*email) <= 254
	}
	return true
}

func trimmed(value *string) *string {
	if value == nil {
		return nil
	}
	text := strings.TrimSpace(*value)
	if text == "" {
		return nil
	}
	return &text
}

// NextSessionCutoff advances past tokens issued in the current JWT second.
func NextSessionCutoff() time.Time { return time.Now().UTC().Truncate(time.Second).Add(time.Second) }
