package identity

import (
	"context"
	"errors"
)

var (
	ErrUnauthenticated = errors.New("authentication required")
	ErrForbidden       = errors.New("access denied")
)

type Actor struct {
	UserID     int64
	SessionID  string
	SuperAdmin bool
	Grants     map[string]int
}

type actorKey struct{}

// WithActor stores an identity verified by the authentication boundary.
func WithActor(ctx context.Context, actor Actor) context.Context {
	return context.WithValue(ctx, actorKey{}, actor)
}

func ActorFrom(ctx context.Context) Actor {
	actor, _ := ctx.Value(actorKey{}).(Actor)
	return actor
}

type Permission int

const (
	Read Permission = 1 << iota
	Create
	Update
	Delete
	All = Read | Create | Update | Delete
)

func (a Actor) Require(scope string, permission Permission) error {
	if a.UserID < 1 {
		return ErrUnauthenticated
	}
	if permission == 0 || permission&^All != 0 ||
		!a.SuperAdmin && Permission(a.Grants[scope])&permission != permission {
		return ErrForbidden
	}
	return nil
}

func (a Actor) RequireAccess(permission Permission) error {
	return a.Require("access", permission)
}

func (a Actor) CanDelegate(scope string, mask int) bool {
	return a.SuperAdmin || a.Grants[scope]&mask == mask
}
