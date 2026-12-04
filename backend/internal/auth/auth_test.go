package auth

import (
	"context"
	"errors"
	"testing"

	"traning_ai/backend/internal/domain"
	"traning_ai/backend/internal/mocks"
)

func TestAuth_RegisterLoginRefresh(t *testing.T) {
	ur := mocks.NewUserRepoMem()
	sr := mocks.NewSessionRepoMem()
	svc := New(ur, sr, NewJWT("test-secret-32-chars-minimum-xyz"))

	ctx := context.Background()
	u, access, refresh, err := svc.Register(ctx, "alice", "a@b.c", "password123")
	if err != nil || u == nil || access == "" || refresh == "" {
		t.Fatalf("register %v", err)
	}
	// duplicate email
	_, _, _, err = svc.Register(ctx, "bob", "a@b.c", "password123")
	if err != domain.ErrEmailTaken {
		t.Fatalf("want EMAIL_TAKEN got %v", err)
	}
	// login ok
	_, access2, refresh2, err := svc.Login(ctx, "a@b.c", "password123")
	if err != nil || access2 == "" || refresh2 == "" {
		t.Fatalf("login %v", err)
	}
	// login bad password
	_, _, _, err = svc.Login(ctx, "a@b.c", "wrong")
	if err != domain.ErrInvalidCredentials {
		t.Fatalf("want INVALID_CREDENTIALS got %v", err)
	}
	if _, _, _, err = svc.Login(ctx, "nobody@b.c", "password123"); err != domain.ErrInvalidCredentials {
		t.Fatalf("unknown email: want INVALID_CREDENTIALS got %v", err)
	}
	// refresh rotation: old token invalidated
	access3, refresh3, err := svc.Refresh(ctx, refresh2)
	if err != nil || access3 == "" || refresh3 == "" {
		t.Fatalf("refresh %v", err)
	}
	_, _, err = svc.Refresh(ctx, refresh2)
	if err != domain.ErrSessionExpired {
		t.Fatalf("old refresh after rotation: want SESSION_EXPIRED got %v", err)
	}
	// JWT verify
	claims, err := NewJWT("test-secret-32-chars-minimum-xyz").Verify(access3)
	if err != nil || claims.UserID != u.ID {
		t.Fatalf("jwt verify %v", err)
	}
	// logout invalidates
	_ = svc.Logout(ctx, refresh3)
	_, _, err = svc.Refresh(ctx, refresh3)
	if err == nil {
		t.Fatal("after logout refresh should fail")
	}
}

func TestPublicRecoveryCannotResetCMSAccounts(t *testing.T) {
	users := mocks.NewUserRepoMem()
	resets := mocks.NewPasswordResetRepoMem()
	service := NewWithResets(users, mocks.NewSessionRepoMem(), resets, NewJWT("test-secret-32-chars-minimum-xyz"))
	for _, role := range []domain.Role{domain.RoleAdmin, domain.RoleEditor, domain.RoleClient} {
		email := string(role) + "@local"
		if err := users.Create(context.Background(), &domain.User{ID: "usr_" + string(role), Username: string(role), Email: email, Role: role}); err != nil {
			t.Fatal(err)
		}
		token, err := service.ForgotPassword(context.Background(), email)
		if err != nil {
			t.Fatal(err)
		}
		if (token != "") != (role == domain.RoleClient) {
			t.Fatalf("unexpected recovery for %s", role)
		}
	}
}

// INT-66: each auth failure has its own code so the UI can say what went wrong.
func TestResetPasswordInvalidTokenCode(t *testing.T) {
	svc := NewWithResets(mocks.NewUserRepoMem(), mocks.NewSessionRepoMem(), mocks.NewPasswordResetRepoMem(), NewJWT("test-secret-32-chars-minimum-xyz"))
	var de *domain.DomainError
	if err := svc.ResetPassword(context.Background(), "no-such-token", "password123"); !errors.As(err, &de) || de.Code != "INVALID_RESET_TOKEN" || de.Status != 401 {
		t.Fatalf("want 401 INVALID_RESET_TOKEN got %v", err)
	}
}
