package users

import (
	"context"
	"errors"
	"fmt"
	"strings"
	"unicode/utf8"

	"github.com/PapilioVPN/core-api/internal/identity"
	"github.com/PapilioVPN/core-api/internal/roles"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
)

var errPasswordLength = errors.New("password must be between 8 and 128 bytes")

type AdminInput struct {
	Username  string
	FirstName string
	LastName  string
	Password  string
}

type PasswordHasher interface {
	Make(string) (string, error)
}

func CreateAdmin(ctx context.Context, pool *pgxpool.Pool, hasher PasswordHasher, input AdminInput) (User, error) {
	username, valid := identity.Username(input.Username)
	if !valid {
		return User{}, errors.New("username must be 3 to 64 characters and start with a letter or digit")
	}
	if len(input.Password) < 8 || len(input.Password) > 128 {
		return User{}, errPasswordLength
	}
	firstName := strings.TrimSpace(input.FirstName)
	lastName := strings.TrimSpace(input.LastName)
	if firstName == "" {
		firstName = username
		if utf8.RuneCountInString(firstName) > 55 {
			firstName = firstName[:55]
		}
	}
	if utf8.RuneCountInString(firstName) > 55 || utf8.RuneCountInString(lastName) > 55 {
		return User{}, errors.New("first and last name must be at most 55 characters each")
	}
	hash, err := hasher.Make(input.Password)
	if err != nil {
		return User{}, fmt.Errorf("hash administrator password: %w", err)
	}

	var admin User
	err = pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
		role, err := roles.NewRepository(tx).Ensure(ctx, roles.CreateInput{
			Key: roles.SuperAdminKey, Title: "Super Admin", IsActive: true,
		})
		if err != nil {
			return fmt.Errorf("ensure super-admin role: %w", err)
		}
		admin, err = NewRepository(tx).Create(ctx, CreateInput{
			Username: username, FirstName: firstName, LastName: lastName, RoleID: role.ID,
			IsActive: true, IsSuperAdmin: true, PasswordHash: &hash,
		})
		var databaseError *pgconn.PgError
		if errors.As(err, &databaseError) && databaseError.ConstraintName == "tbl_users_username_key" {
			return errors.New("username already exists")
		}
		if err != nil {
			return fmt.Errorf("create super admin: %w", err)
		}
		return nil
	})
	if err != nil {
		return User{}, err
	}
	return admin, nil
}
