-- 0.18.0 (INT-68): personal highlights from videos the end user uploads in the Client assistant.
-- Private videos run the normal pipeline but never appear in public lists, search, CMS lists or product exports.
-- Additive and repeatable.
ALTER TABLE videos ADD COLUMN IF NOT EXISTS visibility VARCHAR(10) NOT NULL DEFAULT 'public';
DO $$ BEGIN
    ALTER TABLE videos ADD CONSTRAINT videos_visibility_check CHECK (visibility IN ('public', 'private'));
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE TABLE IF NOT EXISTS user_highlights (
    id         VARCHAR(50) PRIMARY KEY,
    user_id    VARCHAR(50) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    video_id   VARCHAR(50) NOT NULL UNIQUE REFERENCES videos(id) ON DELETE CASCADE,
    clip_id    VARCHAR(50) REFERENCES clips(id) ON DELETE SET NULL,
    title      VARCHAR(255) NOT NULL,
    file_size  BIGINT NOT NULL CHECK (file_size > 0),
    error_code VARCHAR(40),
    started_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    deleted_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_user_highlights_user ON user_highlights (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_user_highlights_expiry ON user_highlights (expires_at) WHERE deleted_at IS NULL;
