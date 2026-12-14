package httpapi

import (
	"fmt"
	"maps"
	"net/url"
	"strconv"
	"strings"

	"github.com/PapilioVPN/core-api/internal/paging"
	web "github.com/goravel/framework/contracts/http"
)

type ListQuery struct {
	Page     paging.Request
	Text     string
	IsActive *bool
}

func ReadPage(ctx web.Context, params url.Values, filters map[string]any) (paging.Request, web.Response) {
	rules := pageRules()
	maps.Copy(rules, filters)
	if response := ValidateFields(ctx, params, rules); response != nil {
		return paging.Request{}, response
	}
	return readPage(ctx)
}

func ReadListQuery(ctx web.Context, params url.Values, textKey string, filters map[string]any) (ListQuery, web.Response) {
	rules := pageRules()
	maps.Copy(rules, filters)
	rules[textKey] = "sometimes|required|string|max:255"
	rules["is_active"] = "sometimes|required|in:1,0,t,T,true,TRUE,True,f,F,false,FALSE,False"
	if response := ValidateFields(ctx, params, rules); response != nil {
		return ListQuery{}, response
	}
	page, response := readPage(ctx)
	if response != nil {
		return ListQuery{}, response
	}
	query := ListQuery{Page: page, Text: searchReplacer.Replace(strings.TrimSpace(ctx.Request().Query(textKey)))}
	if params.Has("is_active") {
		active, _ := strconv.ParseBool(params.Get("is_active"))
		query.IsActive = &active
	}
	return query, nil
}

func pageRules() map[string]any {
	return map[string]any{
		"page":     "sometimes|required|integer|min:1",
		"per_page": fmt.Sprintf("sometimes|required|integer|min:1|max:%d", paging.MaxSize),
	}
}

func readPage(ctx web.Context) (paging.Request, web.Response) {
	query := struct {
		Number int64 `form:"page"`
		Size   int64 `form:"per_page"`
	}{Number: 1, Size: paging.DefaultSize}
	if err := ctx.Request().BindQuery(&query); err != nil {
		return paging.Request{}, Invalid(ctx, "page", "Invalid pagination")
	}
	page := paging.Request{Number: query.Number, Size: query.Size}
	if err := page.Validate(); err != nil {
		return paging.Request{}, Invalid(ctx, "page", "Page is outside the supported range")
	}
	return page, nil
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
