package users

import (
	"fmt"

	"github.com/goravel/framework/contracts/console"
	"github.com/goravel/framework/contracts/console/command"
)

type AdminCmd struct {
	Users Service
}

func (AdminCmd) Signature() string { return "admin:create" }

func (AdminCmd) Description() string { return "Create a super administrator" }

func (AdminCmd) Extend() command.Extend {
	return command.Extend{Flags: []command.Flag{
		&command.StringFlag{Name: "username", Usage: "Username for the new administrator", Required: true},
	}}
}

func (c AdminCmd) Handle(ctx console.Context) error {
	password, err := ctx.Secret("Password")
	if err != nil {
		return err
	}
	user, err := c.Users.CreateSuperAdmin(ctx, ctx.Option("username"), password)
	if err != nil {
		return err
	}
	ctx.Success(fmt.Sprintf("Created super administrator %s", user.Username))
	return nil
}
