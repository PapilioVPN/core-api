package users

import (
	"bufio"
	"errors"
	"fmt"
	"io"
	"os"
	"strings"

	"github.com/goravel/framework/contracts/console"
	"github.com/goravel/framework/contracts/console/command"
	"github.com/goravel/framework/facades"
	"github.com/jackc/pgx/v5/pgxpool"
)

type AdminCommand struct {
	Pool *pgxpool.Pool
}

func (AdminCommand) Signature() string { return "admin:create" }

func (AdminCommand) Description() string {
	return "Create a super administrator with username and password"
}

func (AdminCommand) Extend() command.Extend {
	return command.Extend{Flags: []command.Flag{
		&command.StringFlag{Name: "username", Usage: "Username for the new administrator", Required: true},
		&command.StringFlag{Name: "first-name", Usage: "Optional display first name"},
		&command.StringFlag{Name: "last-name", Usage: "Optional display last name"},
		&command.BoolFlag{Name: "password-stdin", Usage: "Read the password from standard input"},
	}}
}

func (c AdminCommand) Handle(ctx console.Context) error {
	password, err := adminPassword(ctx)
	if err != nil {
		return err
	}
	admin, err := CreateAdmin(ctx, c.Pool, facades.Hash(), AdminInput{
		Username: ctx.Option("username"), FirstName: ctx.Option("first-name"),
		LastName: ctx.Option("last-name"), Password: password,
	})
	if err != nil {
		return err
	}
	ctx.Info(fmt.Sprintf("Created super admin %s (ID %d)", admin.Username, admin.ID))
	return nil
}

func adminPassword(ctx console.Context) (string, error) {
	if ctx.OptionBool("password-stdin") {
		line, err := bufio.NewReader(io.LimitReader(os.Stdin, 130)).ReadString('\n')
		if err != nil && !errors.Is(err, io.EOF) {
			return "", err
		}
		return strings.TrimSuffix(strings.TrimSuffix(line, "\n"), "\r"), nil
	}
	password, err := ctx.Secret("Password")
	if err != nil {
		return "", err
	}
	confirmation, err := ctx.Secret("Confirm password")
	if err != nil {
		return "", err
	}
	if password != confirmation {
		return "", errors.New("password confirmation does not match")
	}
	return password, nil
}
