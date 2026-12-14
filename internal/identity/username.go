package identity

import (
	"regexp"
	"strings"
)

const UsernamePattern = `^[a-z0-9][a-z0-9._-]{2,63}$`

var usernamePattern = regexp.MustCompile(UsernamePattern)

func Username(value string) (string, bool) {
	normalized := strings.ToLower(strings.TrimSpace(value))
	return normalized, usernamePattern.MatchString(normalized)
}
