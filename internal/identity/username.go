package identity

import (
	"regexp"
	"strings"
)

var usernamePattern = regexp.MustCompile(`^[a-z0-9][a-z0-9._-]{2,63}$`)

func Username(value string) (string, bool) {
	normalized := strings.ToLower(strings.TrimSpace(value))
	return normalized, usernamePattern.MatchString(normalized)
}
