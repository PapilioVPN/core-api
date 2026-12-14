package httpapi

import (
	"encoding/json"
	"errors"
	"io"
	"mime"
	"net/http"

	web "github.com/goravel/framework/contracts/http"
)

func Decode(ctx web.Context, dest any) web.Response {
	request := ctx.Request().Origin()
	contentType, _, err := mime.ParseMediaType(request.Header.Get("Content-Type"))
	if err != nil || contentType != "application/json" {
		return Failure(ctx, http.StatusUnsupportedMediaType, "json_required")
	}
	body := http.MaxBytesReader(ctx.Response().Writer(), request.Body, 64<<10)
	defer body.Close()

	decoder := json.NewDecoder(body)
	decoder.DisallowUnknownFields()
	err = decoder.Decode(dest)
	if err == nil {
		err = decoder.Decode(new(json.RawMessage))
		if errors.Is(err, io.EOF) {
			return nil
		}
	}
	var limit *http.MaxBytesError
	if errors.As(err, &limit) {
		return Failure(ctx, http.StatusRequestEntityTooLarge, "body_too_large")
	}
	return Failure(ctx, http.StatusBadRequest, "invalid_json")
}
