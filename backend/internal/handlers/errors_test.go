package handlers

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/gin-gonic/gin"

	"traning_ai/backend/internal/auth"
	"traning_ai/backend/internal/mocks"
)

// INT-66: the UI maps error.code to Vietnamese text, so a wrong password must not look like an expired token.
func TestAuthErrorCodes(t *testing.T) {
	gin.SetMode(gin.TestMode)
	svc := auth.New(mocks.NewUserRepoMem(), mocks.NewSessionRepoMem(), auth.NewJWT("test-secret-32-chars-minimum-xyz"))
	h := NewAuthHandlers(svc, nil, prefsFake{}, nil, nil, nil)
	r := gin.New()
	r.POST("/register", h.Register)
	r.POST("/login", h.Login)
	r.POST("/refresh", h.Refresh)
	call := func(path, body string, cookie *http.Cookie) *httptest.ResponseRecorder {
		req := httptest.NewRequest("POST", path, strings.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		if cookie != nil {
			req.AddCookie(cookie)
		}
		w := httptest.NewRecorder()
		r.ServeHTTP(w, req)
		return w
	}
	if w := call("/register", `{"username":"alice","email":"a@b.c","password":"password123"}`, nil); w.Code != 201 {
		t.Fatalf("register %d %s", w.Code, w.Body)
	}
	for _, tc := range []struct {
		path, body string
		cookie     *http.Cookie
		status     int
		code       string
	}{
		{"/login", `{"email":"a@b.c","password":"wrong-pass"}`, nil, 401, "INVALID_CREDENTIALS"},
		{"/login", `{"email":"x@b.c","password":"password123"}`, nil, 401, "INVALID_CREDENTIALS"},
		{"/login", `{"email":"a@b.c"}`, nil, 422, "VALIDATION_ERROR"},
		{"/refresh", "", nil, 401, "SESSION_EXPIRED"},
		{"/refresh", "", &http.Cookie{Name: "refresh", Value: "revoked"}, 401, "SESSION_EXPIRED"},
	} {
		w := call(tc.path, tc.body, tc.cookie)
		if w.Code != tc.status || !strings.Contains(w.Body.String(), `"code":"`+tc.code+`"`) {
			t.Fatalf("%s %s: want %d %s got %d %s", tc.path, tc.body, tc.status, tc.code, w.Code, w.Body)
		}
		if strings.Contains(w.Body.String(), "Key: ") { // gin validator text must not leak
			t.Fatalf("raw binding error leaked: %s", w.Body)
		}
	}
}
