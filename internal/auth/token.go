package auth

import (
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"strconv"
	"time"

	"github.com/golang-jwt/jwt/v5"
	"github.com/jackc/pgx/v5/pgtype"
)

const (
	tokenIssuer    = "papiliovpn-core-api"
	adminAudience  = "admin"
	accessLifetime = 15 * time.Minute
)

type accessClaims struct {
	SessionID string `json:"sid"`
	jwt.RegisteredClaims
}

func accessKey(appKey string) []byte {
	derive := hmac.New(sha256.New, []byte(appKey))
	derive.Write([]byte("papiliovpn/admin-access/v1"))
	return derive.Sum(nil)
}

func (s *Service) signAccess(record session, now time.Time) (string, time.Time, error) {
	expiry := now.Add(accessLifetime)
	if record.ExpiresAt.Before(expiry) {
		expiry = record.ExpiresAt
	}
	expiry = expiry.UTC().Truncate(time.Second)
	if !expiry.After(now) {
		return "", time.Time{}, ErrSessionUnavailable
	}
	claims := accessClaims{
		SessionID: record.ID,
		RegisteredClaims: jwt.RegisteredClaims{
			Issuer: tokenIssuer, Subject: strconv.FormatInt(record.UserID, 10),
			Audience: jwt.ClaimStrings{adminAudience},
			IssuedAt: jwt.NewNumericDate(now), ExpiresAt: jwt.NewNumericDate(expiry),
		},
	}
	token, err := jwt.NewWithClaims(jwt.SigningMethodHS256, claims).SignedString(s.key)
	return token, expiry, err
}

func (s *Service) verifyAccess(raw string) (int64, string, error) {
	if len(raw) == 0 || len(raw) > 2048 {
		return 0, "", ErrSessionUnavailable
	}
	var claims accessClaims
	token, err := jwt.ParseWithClaims(raw, &claims, func(*jwt.Token) (any, error) {
		return s.key, nil
	}, jwt.WithValidMethods([]string{jwt.SigningMethodHS256.Alg()}),
		jwt.WithIssuer(tokenIssuer), jwt.WithAudience(adminAudience), jwt.WithExpirationRequired(), jwt.WithIssuedAt())
	if err != nil || !token.Valid {
		return 0, "", ErrSessionUnavailable
	}

	id, err := strconv.ParseInt(claims.Subject, 10, 64)
	var sid pgtype.UUID
	if err != nil || id < 1 || sid.Scan(claims.SessionID) != nil || !sid.Valid {
		return 0, "", ErrSessionUnavailable
	}
	return id, claims.SessionID, nil
}

func newRefresh() (string, [sha256.Size]byte) {
	var raw [32]byte
	rand.Read(raw[:])
	return base64.RawURLEncoding.EncodeToString(raw[:]), sha256.Sum256(raw[:])
}

func refreshDigest(token string) ([sha256.Size]byte, error) {
	if len(token) != base64.RawURLEncoding.EncodedLen(32) {
		return [sha256.Size]byte{}, ErrSessionUnavailable
	}
	raw, err := base64.RawURLEncoding.Strict().DecodeString(token)
	if err != nil || len(raw) != 32 {
		return [sha256.Size]byte{}, ErrSessionUnavailable
	}
	return sha256.Sum256(raw), nil
}
