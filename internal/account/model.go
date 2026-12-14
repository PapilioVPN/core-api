package account

type PasswordChange struct {
	Current string `json:"current_password"`
	Next    string `json:"password"`
}
