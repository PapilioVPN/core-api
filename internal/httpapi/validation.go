package httpapi

import (
	"slices"

	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/facades"
)

func ValidateFields(ctx web.Context, values any, rules map[string]any) web.Response {
	result, err := facades.Validation().Make(ctx, values, rules)
	if err != nil {
		return OperationError(ctx, err, nil, "")
	}
	if !result.Fails() {
		return nil
	}
	fields := make([]string, 0)
	for field := range result.Errors().All() {
		fields = append(fields, field)
	}
	slices.Sort(fields)
	field := fields[0]
	return Invalid(ctx, field, result.Errors().One(field))
}
