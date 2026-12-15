"""Exercise live read/services + one AI call with a real confirmed session.

Skips write paths that depend on record_study_activity: those are covered by
the SQL patch and the RPC smoke test.
"""

from __future__ import annotations

import json
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

tokens = json.loads((ROOT / "scripts" / ".probe_tokens.json").read_text(encoding="utf-8"))

fake_streamlit = types.ModuleType("streamlit")
fake_streamlit.session_state = {
    "ga_session": {
        "access_token": tokens["access_token"],
        "refresh_token": tokens["refresh_token"],
        "expires_at": 9999999999,
        "user_id": tokens["user_id"],
        "email": tokens["email"],
    }
}
sys.modules["streamlit"] = fake_streamlit

from backend.auth import guard  # noqa: E402
from backend.services import (  # noqa: E402
    content_library,
    dashboard_service,
    grammar_service,
    progress_service,
    tutor_service,
    vocabulary_service,
)

ctx = guard.load_student_context()
print("context:", ctx.email, ctx.effective_level)

checks = [
    ("dashboard", lambda: dashboard_service.get_dashboard(ctx)),
    ("progress overview", lambda: progress_service.overview(ctx)),
    ("grammar topics", lambda: grammar_service.topics(ctx.client, ctx.effective_level)),
    ("vocab categories", lambda: vocabulary_service.categories(ctx, ctx.effective_level)),
    ("vocab browse", lambda: vocabulary_service.browse(ctx, level_code=ctx.effective_level)),
    ("vocab stats", lambda: vocabulary_service.stats(ctx)),
    ("conversation scenarios", lambda: content_library.conversation_scenarios(ctx.effective_level)),
    ("tutor prompts", lambda: tutor_service.quick_prompts(ctx.effective_level)),
]

for name, fn in checks:
    try:
        result = fn()
        if isinstance(result, dict):
            summary = ", ".join(list(result)[:6])
        elif isinstance(result, list):
            summary = f"{len(result)} items"
        else:
            summary = str(result)[:80]
        print(f"OK   {name}: {summary}")
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL {name}: {type(exc).__name__}: {str(exc)[:300]}")

# One real generation to validate the Groq chain + schema parsing.
try:
    lesson = grammar_service.explain(
        ctx,
        topic="German definite articles",
        level=ctx.effective_level,
        authored_context="der/die/das; gender must be learned with the noun.",
    )
    print("OK   ai grammar explain:", list(lesson)[:8])
    print("     title:", str(lesson.get("title", ""))[:90])
except Exception as exc:  # noqa: BLE001
    print(f"FAIL ai grammar explain: {type(exc).__name__}: {str(exc)[:400]}")
