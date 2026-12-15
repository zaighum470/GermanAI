"""Exercise the AI-backed flows with a real session.

Expected on a project that has not yet run
``database/patches/0003_fix_record_study_activity.sql``: flows that record
activity end with a 42804 DatabaseError *after* their primary write succeeds.
"""

from __future__ import annotations

import json
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

tokens = json.loads((ROOT / "scripts" / ".probe_tokens.json").read_text(encoding="utf-8"))
fake = types.ModuleType("streamlit")
fake.session_state = {
    "ga_session": {
        "access_token": tokens["access_token"],
        "refresh_token": tokens["refresh_token"],
        "expires_at": 9999999999,
        "user_id": tokens["user_id"],
        "email": tokens["email"],
    }
}
sys.modules["streamlit"] = fake

from backend.auth import guard  # noqa: E402
from backend.services import content_library, conversation_service, quiz_service, writing_service  # noqa: E402

ctx = guard.load_student_context()


def run(name, fn):
    try:
        result = fn()
        summary = list(result)[:8] if isinstance(result, dict) else str(result)[:100]
        print(f"OK   {name}: {summary}")
        return result
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL {name}: {type(exc).__name__}: {str(exc)[:300]}")
        return None


quiz = run(
    "quiz generate (AI)",
    lambda: quiz_service.generate(
        ctx, level=ctx.effective_level, quiz_type="multiple_choice", category="vocabulary", count=3
    ),
)
if quiz:
    print("     questions:", len(quiz.get("questions", [])), "attempt:", quiz["attempt"]["id"][:8])

scenario = (content_library.conversation_scenarios(ctx.effective_level) or [None])[0]
conversation = run(
    "conversation start",
    lambda: conversation_service.start_scenario(ctx, scenario, ctx.effective_level),
) if scenario else None

if conversation:
    run(
        "conversation reply (AI + activity)",
        lambda: conversation_service.send_message(
            ctx, str(conversation["id"]), "Hallo! Wie geht es dir?"
        ),
    )

task = (writing_service.tasks(ctx.effective_level) or [None])[0]
if task:
    run(
        "writing evaluate (AI + activity)",
        lambda: writing_service.evaluate(
            ctx,
            level=ctx.effective_level,
            task_type=str(task.get("task_type") or "message"),
            task_prompt=str(task.get("prompt") or "Write a short message."),
            text="Hallo, ich heiße Probe. Ich komme aus Pakistan und wohne jetzt in Berlin. "
            "Ich lerne Deutsch, weil ich hier arbeiten möchte. Meine Familie ist klein: "
            "meine Mutter, mein Vater und mein Bruder. Am Wochenende koche ich gern.",
        ),
    )
