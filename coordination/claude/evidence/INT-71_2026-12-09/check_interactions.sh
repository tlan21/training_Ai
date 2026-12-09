#!/usr/bin/env bash
# INT-71: real training data path, read-only on the DB: ttv2-export (Go, product export) → verify_ttv2_bundle (schema/provenance + D19
# gate) → interaction_report.py (per-user labels). Outputs go to D:/tmp/int71/check (real user data: never commit). DSN is not printed.
#   bash coordination/claude/evidence/INT-71_2026-12-09/check_interactions.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
OUT=D:/tmp/int71/check
PY="$REPO/ai-core/.venv/Scripts/python.exe"   # ai_core imports torch
TS=$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$OUT/bin"
(cd "$REPO/backend" && GOOS=linux GOARCH=amd64 CGO_ENABLED=0 go build -ldflags "-X main.revision=$(git rev-parse --short HEAD)" -o "$OUT/bin/ttv2-export" ./cmd/ttv2-export)
IMG=$(docker inspect -f '{{.Config.Image}}' video-ai-gateway-1)
DSN=$(docker exec video-ai-gateway-1 printenv POSTGRES_DSN)
MSYS_NO_PATHCONV=1 docker run --rm --network video-ai_default -e POSTGRES_DSN="$DSN" -v "$OUT:/out" --entrypoint /out/bin/ttv2-export "$IMG" -out "/out/$TS" -environment local
docker exec video-ai-postgres-1 psql -X -U app -d video_ai -At -c \
  "select json_object_agg(id, name) from (select id, username as name from users union all select id, title from videos) t;" > "$OUT/names.json"
(cd "$REPO/ai-core" && "$PY" -m ai_core.scripts.verify_ttv2_bundle "$OUT/$TS" --out "$OUT/verify_$TS.json" > /dev/null)
python - "$OUT/verify_$TS.json" <<'EOF'
import json, sys
v = json.load(open(sys.argv[1], encoding="utf-8"))
print("VERIFY:", json.dumps({k: v[k] for k in v if not isinstance(v[k], (list, dict)) or k in ("gate", "counts", "dropped")}, ensure_ascii=False))
EOF
"$PY" "$HERE/interaction_report.py" "$OUT/$TS" "$OUT/names.json"
