package bootstrap

import (
	"mime"
	"net/http"

	web "github.com/goravel/framework/contracts/http"
)

type jsonRequests struct{}

func (jsonRequests) Signature() string { return "core:json-requests" }

func (jsonRequests) Handle(ctx web.Context) {
	request := ctx.Request()
	switch request.Method() {
	case http.MethodDelete:
		if request.Origin().ContentLength == 0 {
			request.Next()
			return
		}
		fallthrough
	case http.MethodPost, http.MethodPatch, http.MethodPut:
		mediaType, _, err := mime.ParseMediaType(request.Header("Content-Type"))
		if err != nil || mediaType != "application/json" {
			_ = ctx.Response().NoContent(http.StatusUnsupportedMediaType).Abort()
			return
		}
	}
	request.Next()
}
