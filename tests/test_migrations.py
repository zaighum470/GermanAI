"""Static guards for the SQL migrations.

These tests keep the schema and the documented data model in sync. They do not
need a live database; the live RLS verification procedure lives in
`database/README.md`.
"""

from __future__ import annotations

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = PROJECT_ROOT / "database" / "migrations"

EXPECTED_TABLES = {
    "profiles",
    "student_preferences",
    "cefr_levels",
    "modules",
    "lessons",
    "lesson_progress",
    "grammar_topics",
    "vocabulary",
    "student_vocabulary",
    "vocabulary_reviews",
    "conversations",
    "conversation_messages",
    "quiz_attempts",
    "quiz_questions",
    "quiz_answers",
    "writing_submissions",
    "speaking_attempts",
    "listening_attempts",
    "reading_attempts",
    "learning_streaks",
    "daily_activity",
    "achievements",
}


def _read(name: str) -> str:
    return (MIGRATIONS / name).read_text(encoding="utf-8")


def test_schema_defines_every_required_table() -> None:
    sql = _read("0001_initial_schema.sql")
    defined = set(re.findall(r"create table if not exists public\.(\w+)", sql, flags=re.IGNORECASE))
    assert EXPECTED_TABLES <= defined, f"Missing tables: {EXPECTED_TABLES - defined}"


def test_rls_enabled_on_every_table() -> None:
    sql = _read("0002_rls_policies.sql")
    protected = set(re.findall(r"alter table public\.(\w+)\s+enable row level security", sql, flags=re.IGNORECASE))
    assert EXPECTED_TABLES <= protected, f"RLS missing on: {EXPECTED_TABLES - protected}"
    assert len(protected) == len(EXPECTED_TABLES)


def test_anon_has_no_table_privileges() -> None:
    sql = _read("0002_rls_policies.sql")
    assert "revoke all on all tables in schema public from anon;" in sql
    assert not re.search(r"grant\s+.+\s+to\s+anon", sql, flags=re.IGNORECASE)


def test_every_policy_targets_authenticated_role() -> None:
    sql = _read("0002_rls_policies.sql")
    policies = re.findall(r"create policy .+?;", sql, flags=re.DOTALL | re.IGNORECASE)
    assert policies
    for policy in policies:
        assert re.search(r"\bto authenticated\b", policy, flags=re.IGNORECASE), policy


def test_curriculum_is_read_only_for_students() -> None:
    sql = _read("0002_rls_policies.sql")
    curriculum = ["cefr_levels", "modules", "lessons", "grammar_topics", "vocabulary"]
    for table in curriculum:
        assert re.search(
            rf"grant select on [^;]*public\.{table}[^;]*to authenticated",
            sql,
            flags=re.IGNORECASE,
        ), table
        for operation in ("insert", "update", "delete"):
            assert not re.search(
                rf"grant [^;]*\b{operation}\b[^;]*public\.{table}\b",
                sql,
                flags=re.IGNORECASE,
            ), f"{table} must not be {operation}-able by students"


def test_profiles_cannot_be_self_escalated_to_admin() -> None:
    sql = _read("0002_rls_policies.sql")
    update_grant = re.search(r"grant update \(([^)]*)\) on public\.profiles", sql, flags=re.IGNORECASE)
    assert update_grant, "profiles update grant missing"
    granted_columns = {column.strip() for column in update_grant.group(1).split(",")}
    assert "role" not in granted_columns
    assert "email" not in granted_columns


def test_auth_trigger_bootstraps_new_students() -> None:
    sql = _read("0001_initial_schema.sql")
    assert "create trigger on_auth_user_created" in sql
    assert "insert into public.profiles" in sql
    assert "insert into public.student_preferences" in sql
    assert "insert into public.learning_streaks" in sql


def test_study_activity_rpc_widths_match_schema() -> None:
    """daily_activity counters are smallint but the RPC returns integer."""
    sql = _read("0003_learning_functions.sql")
    for column in (
        "minutes_spent",
        "lessons_completed",
        "quizzes_completed",
        "vocabulary_reviewed",
    ):
        assert f"v_activity.{column}::integer" in sql, (
            f"{column} must be cast to integer in record_study_activity's "
            "RETURN QUERY or PostgreSQL raises 42804 at call time"
        )
