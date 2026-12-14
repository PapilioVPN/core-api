package bootstrap

import (
	"net"
	"net/http"
	"strconv"

	"github.com/PapilioVPN/core-api/internal/httpapi"
	"github.com/PapilioVPN/core-api/internal/identity"
	web "github.com/goravel/framework/contracts/http"
	"github.com/goravel/framework/facades"
	"github.com/goravel/framework/http/limit"
)

func registerRateLimits() {
	limiter := facades.RateLimiter()
	limiter.For("admin-login", func(ctx web.Context) web.Limit {
		return limit.PerMinute(10).By(clientIP(ctx)).Response(tooManyRequests)
	})
	limiter.For("admin-refresh", func(ctx web.Context) web.Limit {
		return limit.PerMinute(60).By(clientIP(ctx)).Response(tooManyRequests)
	})
	limiter.For("admin-access", func(ctx web.Context) web.Limit {
		return limit.PerMinute(300).By(operatorKey(ctx)).Response(tooManyRequests)
	})
	limiter.For("admin-password", func(ctx web.Context) web.Limit {
		return limit.PerMinute(5).By(operatorKey(ctx)).Response(tooManyRequests)
	})
}

func clientIP(ctx web.Context) string {
	address := ctx.Request().Origin().RemoteAddr
	if host, _, err := net.SplitHostPort(address); err == nil {
		return host
	}
	return address
}

func operatorKey(ctx web.Context) string {
	return strconv.FormatInt(identity.ActorFrom(ctx).UserID, 10)
}

func tooManyRequests(ctx web.Context) {
	_ = httpapi.Failure(ctx, http.StatusTooManyRequests, "rate_limited").Abort()
}
