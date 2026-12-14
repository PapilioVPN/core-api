package httpinput

import (
	"errors"
	"mime"
	"net/http"
	"strconv"

	web "github.com/goravel/framework/contracts/http"
)

func ID(ctx web.Context, name string) (int64, bool) {
	id, err := strconv.ParseInt(ctx.Request().Route(name), 10, 64)
	return id, err == nil && id > 0
}

func BindJSON(ctx web.Context, dest any, limit int64) web.Response {
	request := ctx.Request()
	mediaType, _, err := mime.ParseMediaType(request.Header("Content-Type"))
	if err != nil || mediaType != "application/json" {
		return ctx.Response().NoContent(http.StatusUnsupportedMediaType)
	}
	request.Origin().Body = http.MaxBytesReader(ctx.Response().Writer(), request.Origin().Body, limit)
	if err := request.Bind(dest); err != nil {
		var limitError *http.MaxBytesError
		if errors.As(err, &limitError) {
			return ctx.Response().NoContent(http.StatusRequestEntityTooLarge)
		}
		return ctx.Response().NoContent(http.StatusBadRequest)
	}
	return nil
}
