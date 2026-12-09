"""INT-71 (user 2026-12-09: "không cần đánh dấu tài khoản nào là unknown"): set every users/videos row still 'unknown' to what
pg.trainingOrigin(configured="product", …) would give today — 'test' for the automatic test patterns, else 'product'.
Rows already 'test'/'product' are untouched. One transaction; backfill_manifest.json keeps ids + old/new origin only (no names).

  python coordination/claude/evidence/INT-71_2026-12-09/backfill_origin.py
"""
import json, pathlib, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).parent
# Same rule as backend/internal/adapters/pg/training_origin.go (prefixes + example domains), lower-cased and trimmed.
TEST = r"^(e2e-|int02-|int04-|int-|t4-|demo-|test-|claude-qa-)|@example\.(test|com)$"
RULE = {"users": f"(lower(trim(username)) ~ '{TEST}' OR lower(trim(email)) ~ '{TEST}')",
        "videos": f"lower(trim(title)) ~ '{TEST}'"}


def psql(sql):
    return subprocess.check_output(["docker", "exec", "-i", "video-ai-postgres-1", "psql", "-X", "-v", "ON_ERROR_STOP=1", "-U", "app",
                                    "-d", "video_ai", "-At"], input=sql, text=True, encoding="utf-8").strip()


out = ROOT / "backfill_manifest.json"
assert not out.exists(), "already applied"
plan = {t: [json.loads(r) for r in psql(
    f"select json_build_object('id',id,'old',training_origin,'new',CASE WHEN {rule} THEN 'test' ELSE 'product' END) "
    f"from {t} where training_origin='unknown' order by id;").splitlines() if r] for t, rule in RULE.items()}
sql = "BEGIN;\n" + "".join(f"UPDATE {t} SET training_origin = CASE WHEN {rule} THEN 'test' ELSE 'product' END WHERE training_origin='unknown';\n"
                           for t, rule in RULE.items()) + "COMMIT;\n"
print(psql(sql))
after = {t: dict(r.split("|") for r in psql(f"select training_origin, count(*) from {t} group by 1;").splitlines()) for t in RULE}
out.write_text(json.dumps({"rule": TEST, "changed": plan, "after_counts": after}, indent=1), encoding="utf-8")
print({t: {"changed": len(v), "to_product": sum(r["new"] == "product" for r in v), "to_test": sum(r["new"] == "test" for r in v)}
       for t, v in plan.items()}, after)
