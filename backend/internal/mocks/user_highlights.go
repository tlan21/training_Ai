package mocks

import (
	"context"
	"sort"
	"sync"
	"time"

	"traning_ai/backend/internal/domain"
)

// UserHighlightRepoMem — INT-68 in-memory twin of pg.UserHighlightRepo (Jobs needed for CountActive).
type UserHighlightRepoMem struct {
	Jobs *JobRepoMem
	mu   sync.Mutex
	M    map[string]*domain.UserHighlight
}

func NewUserHighlightRepoMem(jobs *JobRepoMem) *UserHighlightRepoMem {
	return &UserHighlightRepoMem{Jobs: jobs, M: map[string]*domain.UserHighlight{}}
}

func (r *UserHighlightRepoMem) Create(_ context.Context, h *domain.UserHighlight) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	cp := *h
	r.M[h.ID] = &cp
	return nil
}

func (r *UserHighlightRepoMem) Get(_ context.Context, id, userID string) (*domain.UserHighlight, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	h, ok := r.M[id]
	if !ok || h.UserID != userID || h.DeletedAt != nil {
		return nil, domain.ErrNotFound
	}
	cp := *h
	return &cp, nil
}

func (r *UserHighlightRepoMem) GetByVideo(_ context.Context, videoID string) (*domain.UserHighlight, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	for _, h := range r.M {
		if h.VideoID == videoID {
			cp := *h
			return &cp, nil
		}
	}
	return nil, domain.ErrNotFound
}

func (r *UserHighlightRepoMem) ListByUser(_ context.Context, userID string) ([]domain.UserHighlight, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	items := []domain.UserHighlight{}
	for _, h := range r.M {
		if h.UserID == userID && h.DeletedAt == nil {
			items = append(items, *h)
		}
	}
	sort.Slice(items, func(i, j int) bool { return items[i].CreatedAt.After(items[j].CreatedAt) })
	return items, nil
}

func (r *UserHighlightRepoMem) CountCreatedSince(_ context.Context, userID string, since time.Time) (int, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	n := 0
	for _, h := range r.M {
		if h.UserID == userID && !h.CreatedAt.Before(since) {
			n++
		}
	}
	return n, nil
}

func (r *UserHighlightRepoMem) CountActive(ctx context.Context) (int, error) {
	r.mu.Lock()
	var videos []string
	for _, h := range r.M {
		if h.DeletedAt == nil {
			videos = append(videos, h.VideoID)
		}
	}
	r.mu.Unlock()
	n := 0
	for _, v := range videos {
		if job, err := r.Jobs.GetByVideo(ctx, v); err == nil && (job.Status == domain.JobPending || job.Status == domain.JobRunning) {
			n++
		}
	}
	return n, nil
}

func (r *UserHighlightRepoMem) edit(id string, fn func(h *domain.UserHighlight) error) error {
	r.mu.Lock()
	defer r.mu.Unlock()
	h, ok := r.M[id]
	if !ok {
		return domain.ErrNotFound
	}
	return fn(h)
}

func (r *UserHighlightRepoMem) MarkStarted(_ context.Context, id string) error {
	return r.edit(id, func(h *domain.UserHighlight) error {
		if h.StartedAt != nil || h.DeletedAt != nil {
			return domain.ErrConflict
		}
		now := time.Now()
		h.StartedAt = &now
		return nil
	})
}

func (r *UserHighlightRepoMem) SetClip(_ context.Context, id, clipID string) error {
	return r.edit(id, func(h *domain.UserHighlight) error { h.ClipID = &clipID; return nil })
}

func (r *UserHighlightRepoMem) SetError(_ context.Context, id, code string) error {
	return r.edit(id, func(h *domain.UserHighlight) error { h.ErrorCode = &code; return nil })
}

func (r *UserHighlightRepoMem) MarkDeleted(_ context.Context, id string) error {
	return r.edit(id, func(h *domain.UserHighlight) error {
		if h.DeletedAt == nil {
			now := time.Now()
			h.DeletedAt = &now
		}
		return nil
	})
}

func (r *UserHighlightRepoMem) ListExpired(_ context.Context, before time.Time) ([]domain.UserHighlight, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	items := []domain.UserHighlight{}
	for _, h := range r.M {
		if h.DeletedAt == nil && h.ExpiresAt.Before(before) {
			items = append(items, *h)
		}
	}
	return items, nil
}
