package auth

import "time"

type Credentials struct {
	Username string `json:"username"`
	Password string `json:"password"`
}

type Token struct {
	AccessToken      string    `json:"access_token"`
	TokenType        string    `json:"token_type"`
	RefreshToken     string    `json:"refresh_token"`
	AccessExpiresAt  time.Time `json:"access_expires_at"`
	RefreshExpiresAt time.Time `json:"refresh_expires_at"`
}

type Refresh struct {
	Token string `json:"refresh_token"`
}

type Session struct {
	AccessKey   string `gorm:"primaryKey"`
	RefreshHash string
	UserID      int64
	CreatedAt   time.Time
	ExpiresAt   time.Time
}

func (Session) TableName() string { return "auth_sessions" }
