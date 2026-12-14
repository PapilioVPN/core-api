package httpapi

import (
	"net/url"
	"strconv"
	"strings"

	"github.com/PapilioVPN/core-api/internal/paging"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/facades"
)

type ListQuery struct {
	Page     paging.Request
	Text     string
	IsActive *bool
}

func ReadPage(ctx web.Context, params url.Values) (paging.Request, web.Response) {
	page := paging.Request{Number: 1, Size: paging.DefaultSize}
	if params.Has("page") {
		number, ok := PositiveID(params.Get("page"))
		if !ok {
			return paging.Request{}, Invalid(ctx, "page", "Page must be a positive integer")
		}
		page.Number = number
	}
	if params.Has("per_page") {
		size, ok := PositiveID(params.Get("per_page"))
		if !ok || size > paging.MaxSize {
			return paging.Request{}, Invalid(ctx, "per_page", "Page size must be between 1 and 100")
		}
		page.Size = size
	}
	if err := page.Validate(); err != nil {
		return paging.Request{}, Invalid(ctx, "page", "Page is outside the supported range")
	}
	return page, nil
}

func ReadListQuery(ctx web.Context, params url.Values, textKey string) (ListQuery, web.Response) {
	page, response := ReadPage(ctx, params)
	if response != nil {
		return ListQuery{}, response
	}
	query := ListQuery{Page: page}
	if params.Has("is_active") {
		active, err := strconv.ParseBool(params.Get("is_active"))
		if err != nil {
			return ListQuery{}, Invalid(ctx, "is_active", "Active must be a boolean")
		}
		query.IsActive = &active
	}
	if params.Has(textKey) {
		raw := params.Get(textKey)
		validator, err := facades.Validation().Make(ctx, map[string]any{textKey: raw},
			map[string]any{textKey: "required|string|max:255"})
		if err != nil {
			return ListQuery{}, OperationError(ctx, err, nil, "")
		}
		if validator.Fails() {
			return ListQuery{}, Invalid(ctx, textKey, "Search text must be between 1 and 255 characters")
		}
		query.Text = searchReplacer.Replace(strings.TrimSpace(raw))
	}
	return query, nil
}

func PositiveID(raw string) (int64, bool) {
	value, err := strconv.ParseInt(raw, 10, 64)
	return value, err == nil && value > 0
}

var searchReplacer = strings.NewReplacer(
	"ي", "ی", "ك", "ک",
	"٠", "0", "١", "1", "٢", "2", "٣", "3", "٤", "4", "٥", "5", "٦", "6", "٧", "7", "٨", "8", "٩", "9",
	"۰", "0", "۱", "1", "۲", "2", "۳", "3", "۴", "4", "۵", "5", "۶", "6", "۷", "7", "۸", "8", "۹", "9",
)
