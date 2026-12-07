package pg

import (
	"context"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"traning_ai/backend/internal/domain"
)

// UserHighlightRepo — INT-68 (migration 011).
type UserHighlightRepo struct{ DB *pgxpool.Pool }

const userHighlightColumns = `id,user_id,video_id,clip_id,title,file_size,error_code,started_at,created_at,expires_at,deleted_at`

func scanUserHighlight(row pgx.Row) (*domain.UserHighlight, error) {
	var h domain.UserHighlight
	err := row.Scan(&h.ID, &h.UserID, &h.VideoID, &h.ClipID, &h.Title, &h.FileSize, &h.ErrorCode, &h.StartedAt, &h.CreatedAt, &h.ExpiresAt, &h.DeletedAt)
	return &h, notFound(err, domain.ErrNotFound)
}

func (r *UserHighlightRepo) list(ctx context.Context, sql string, args ...any) ([]domain.UserHighlight, error) {
	rows, err := r.DB.Query(ctx, sql, args...)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	items := []domain.UserHighlight{}
	for rows.Next() {
		h, err := scanUserHighlight(rows)
		if err != nil {
			return nil, err
		}
		items = append(items, *h)
	}
	return items, rows.Err()
}

func (r *UserHighlightRepo) Create(ctx context.Context, h *domain.UserHighlight) error {
	_, err := r.DB.Exec(ctx, `INSERT INTO user_highlights(id,user_id,video_id,title,file_size,created_at,expires_at) VALUES($1,$2,$3,$4,$5,$6,$7)`,
		h.ID, h.UserID, h.VideoID, h.Title, h.FileSize, h.CreatedAt, h.ExpiresAt)
	return err
}

func (r *UserHighlightRepo) Get(ctx context.Context, id, userID string) (*domain.UserHighlight, error) {
	return scanUserHighlight(r.DB.QueryRow(ctx, `SELECT `+userHighlightColumns+` FROM user_highlights WHERE id=$1 AND user_id=$2 AND deleted_at IS NULL`, id, userID))
}

func (r *UserHighlightRepo) GetByVideo(ctx context.Context, videoID string) (*domain.UserHighlight, error) {
	return scanUserHighlight(r.DB.QueryRow(ctx, `SELECT `+userHighlightColumns+` FROM user_highlights WHERE video_id=$1`, videoID))
}

func (r *UserHighlightRepo) ListByUser(ctx context.Context, userID string) ([]domain.UserHighlight, error) {
	return r.list(ctx, `SELECT `+userHighlightColumns+` FROM user_highlights WHERE user_id=$1 AND deleted_at IS NULL ORDER BY created_at DESC,id DESC LIMIT 50`, userID)
}

func (r *UserHighlightRepo) CountCreatedSince(ctx context.Context, userID string, since time.Time) (int, error) {
	var n int
	err := r.DB.QueryRow(ctx, `SELECT count(*) FROM user_highlights WHERE user_id=$1 AND created_at>=$2`, userID, since).Scan(&n)
	return n, err
}

func (r *UserHighlightRepo) CountActive(ctx context.Context) (int, error) {
	var n int
	err := r.DB.QueryRow(ctx, `SELECT count(*) FROM user_highlights h JOIN video_processing_jobs j ON j.video_id=h.video_id
	 WHERE h.deleted_at IS NULL AND j.status IN ('pending','running')`).Scan(&n)
	return n, err
}

func (r *UserHighlightRepo) MarkStarted(ctx context.Context, id string) error {
	err := update(ctx, r.DB, `UPDATE user_highlights SET started_at=now() WHERE id=$1 AND started_at IS NULL AND deleted_at IS NULL`, id)
	if errors.Is(err, domain.ErrNotFound) {
		return domain.ErrConflict
	}
	return err
}

func (r *UserHighlightRepo) SetClip(ctx context.Context, id, clipID string) error {
	return update(ctx, r.DB, `UPDATE user_highlights SET clip_id=$2 WHERE id=$1`, id, clipID)
}

func (r *UserHighlightRepo) SetError(ctx context.Context, id, code string) error {
	return update(ctx, r.DB, `UPDATE user_highlights SET error_code=$2 WHERE id=$1`, id, code)
}

func (r *UserHighlightRepo) MarkDeleted(ctx context.Context, id string) error {
	return update(ctx, r.DB, `UPDATE user_highlights SET deleted_at=coalesce(deleted_at,now()) WHERE id=$1`, id)
}

func (r *UserHighlightRepo) ListExpired(ctx context.Context, before time.Time) ([]domain.UserHighlight, error) {
	return r.list(ctx, `SELECT `+userHighlightColumns+` FROM user_highlights WHERE deleted_at IS NULL AND expires_at<$1 ORDER BY expires_at LIMIT 100`, before)
}
