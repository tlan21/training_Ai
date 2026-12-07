package pg

import (
	"context"
	"errors"
	"os"
	"strconv"
	"testing"
	"time"

	"traning_ai/backend/internal/domain"
)

// INT-68 (migration 011): private videos stay out of every public/CMS read; personal highlight repository semantics.
func TestUserHighlights_RealPrivateFilteringAndRepository(t *testing.T) {
	db := integrationDB(t)
	ctx := context.Background()
	migration, err := os.ReadFile("../../../../infra/postgres/migrations/011_user_highlights.sql")
	if err != nil {
		t.Fatal(err)
	}
	for i := 0; i < 2; i++ { // additive + repeatable
		if _, err := db.Exec(ctx, string(migration)); err != nil {
			t.Fatal(err)
		}
	}
	s := strconv.FormatInt(time.Now().UnixNano(), 36)
	owner, other := "usr_ho_"+s, "usr_ht_"+s
	public, private := "vid_hp_"+s, "vid_hv_"+s
	exec := func(sql string, args ...any) {
		t.Helper()
		if _, err := db.Exec(ctx, sql, args...); err != nil {
			t.Fatal(err)
		}
	}
	t.Cleanup(func() {
		_, _ = db.Exec(ctx, `DELETE FROM videos WHERE id=ANY($1::text[])`, []string{public, private})
		_, _ = db.Exec(ctx, `DELETE FROM users WHERE id=ANY($1::text[])`, []string{owner, other})
	})
	exec(`INSERT INTO users(id,username,email,password_hash,role) VALUES($1,$1,$1,'t','client'),($2,$2,$2,'t','client')`, owner, other)
	videos := &VideoRepo{DB: db}
	for _, v := range []*domain.Video{
		{ID: public, Title: "INT68 công khai " + s, RawFilePath: "raw-videos/" + public + ".mp4", Status: domain.VideoProcessed},
		{ID: private, Title: "INT68 riêng " + s, RawFilePath: "raw-videos/" + private + ".mp4", Status: domain.VideoProcessed, UploadedBy: &owner, Visibility: domain.VisibilityPrivate},
	} {
		if err := videos.Create(ctx, v); err != nil {
			t.Fatal(err)
		}
	}
	if v, err := videos.Get(ctx, private); err != nil || v.Visibility != domain.VisibilityPrivate {
		t.Fatalf("private visibility not stored: %+v %v", v, err)
	}
	if v, err := videos.Get(ctx, public); err != nil || v.Visibility != domain.VisibilityPublic {
		t.Fatalf("default visibility: %+v %v", v, err)
	}
	if _, err := videos.GetProcessed(ctx, private); err == nil {
		t.Fatal("GetProcessed returned the private video")
	}
	if _, err := videos.GetProcessed(ctx, public); err != nil {
		t.Fatalf("public video hidden: %v", err)
	}
	contains := func(items []domain.Video, id string) bool {
		for _, v := range items {
			if v.ID == id {
				return true
			}
		}
		return false
	}
	processed := string(domain.VideoProcessed)
	listed, _, err := videos.List(ctx, &processed, 1, 1000)
	if err != nil || contains(listed, private) || !contains(listed, public) {
		t.Fatalf("List: private=%v public=%v err=%v", contains(listed, private), contains(listed, public), err)
	}
	cms, _, err := videos.ListCMS(ctx, domain.CMSVideoFilter{Query: "INT68", Page: 1, Size: 100})
	if err != nil || contains(cms, private) || !contains(cms, public) {
		t.Fatalf("ListCMS: private=%v public=%v err=%v", contains(cms, private), contains(cms, public), err)
	}
	page, _, err := videos.ListPublicPage(ctx, "", "newest", "", 50)
	if err != nil || contains(page, private) {
		t.Fatalf("ListPublicPage: private=%v err=%v", contains(page, private), err)
	}
	jobs := &JobRepo{DB: db}
	job, err := jobs.Create(ctx, private)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := jobs.Create(ctx, public); err != nil {
		t.Fatal(err)
	}
	all, err := jobs.List(ctx, nil)
	if err != nil {
		t.Fatal(err)
	}
	for _, j := range all {
		if j.VideoID == private {
			t.Fatal("CMS job list shows the private job")
		}
	}
	if err := jobs.SetProcessingOptions(ctx, job.ID, domain.ProcessingOptions{AutoHighlightEnabled: true, PrivateHighlight: true}); err != nil {
		t.Fatal(err)
	}
	if j, _ := jobs.Get(ctx, job.ID); j.ProcessingOptions == nil || !j.ProcessingOptions.PrivateHighlight {
		t.Fatalf("private_highlight option lost: %+v", j.ProcessingOptions)
	}

	repo := &UserHighlightRepo{DB: db}
	now := time.Now().UTC().Truncate(time.Second)
	h := &domain.UserHighlight{ID: "uhl_" + s, UserID: owner, VideoID: private, Title: "riêng", FileSize: 1234, CreatedAt: now, ExpiresAt: now.Add(time.Hour)}
	if err := repo.Create(ctx, h); err != nil {
		t.Fatal(err)
	}
	if _, err := repo.Get(ctx, h.ID, other); !errors.Is(err, domain.ErrNotFound) {
		t.Fatalf("other user read: %v", err)
	}
	if n, _ := repo.CountCreatedSince(ctx, owner, now.Add(-time.Minute)); n != 1 {
		t.Fatalf("quota count %d", n)
	}
	if n, err := repo.CountActive(ctx); err != nil || n < 1 {
		t.Fatalf("pending private job not active: %d %v", n, err)
	}
	if err := repo.MarkStarted(ctx, h.ID); err != nil {
		t.Fatal(err)
	}
	if err := repo.MarkStarted(ctx, h.ID); !errors.Is(err, domain.ErrConflict) {
		t.Fatalf("second start: %v", err)
	}
	if err := repo.SetError(ctx, h.ID, "NO_AI_HIGHLIGHTS"); err != nil {
		t.Fatal(err)
	}
	got, err := repo.Get(ctx, h.ID, owner)
	if err != nil || got.StartedAt == nil || got.ErrorCode == nil || *got.ErrorCode != "NO_AI_HIGHLIGHTS" || got.FileSize != 1234 {
		t.Fatalf("stored highlight: %+v %v", got, err)
	}
	if byVideo, err := repo.GetByVideo(ctx, private); err != nil || byVideo.ID != h.ID {
		t.Fatalf("by video: %+v %v", byVideo, err)
	}
	if list, _ := repo.ListByUser(ctx, owner); len(list) != 1 {
		t.Fatalf("list: %d", len(list))
	}
	expired, err := repo.ListExpired(ctx, now.Add(2*time.Hour))
	found := false
	for _, e := range expired {
		found = found || e.ID == h.ID
	}
	if err != nil || !found {
		t.Fatalf("expired: %v %v", found, err)
	}
	if err := repo.MarkDeleted(ctx, h.ID); err != nil {
		t.Fatal(err)
	}
	if _, err := repo.Get(ctx, h.ID, owner); !errors.Is(err, domain.ErrNotFound) {
		t.Fatalf("deleted highlight readable: %v", err)
	}
	if n, _ := repo.CountCreatedSince(ctx, owner, now.Add(-time.Minute)); n != 1 {
		t.Fatalf("deleted row must still count for the quota: %d", n)
	}
}
