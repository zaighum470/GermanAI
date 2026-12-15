-- =============================================================================
-- GermanAI — 0002 Row Level Security + least-privilege grants
-- =============================================================================
-- Run AFTER 0001_initial_schema.sql.
--
-- Defence in depth:
--   1. RLS on every public table.
--   2. Explicit GRANTs: students may read the curriculum and write only their
--      own learning records.
--   3. Column-level grants on profiles stop students from changing their role
--      or email address.
--
-- service_role bypasses RLS. It is used only from the Supabase SQL editor /
-- CLI for seeding and administration — never from the Streamlit app.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- Enable RLS everywhere
-- -----------------------------------------------------------------------------
alter table public.cefr_levels            enable row level security;
alter table public.profiles               enable row level security;
alter table public.student_preferences    enable row level security;
alter table public.modules                enable row level security;
alter table public.lessons                enable row level security;
alter table public.lesson_progress        enable row level security;
alter table public.grammar_topics         enable row level security;
alter table public.vocabulary             enable row level security;
alter table public.student_vocabulary     enable row level security;
alter table public.vocabulary_reviews     enable row level security;
alter table public.conversations          enable row level security;
alter table public.conversation_messages  enable row level security;
alter table public.quiz_attempts          enable row level security;
alter table public.quiz_questions         enable row level security;
alter table public.quiz_answers           enable row level security;
alter table public.writing_submissions    enable row level security;
alter table public.speaking_attempts      enable row level security;
alter table public.listening_attempts     enable row level security;
alter table public.reading_attempts       enable row level security;
alter table public.learning_streaks       enable row level security;
alter table public.daily_activity         enable row level security;
alter table public.achievements           enable row level security;

-- -----------------------------------------------------------------------------
-- Least-privilege grants (Supabase grants ALL by default on new tables)
-- -----------------------------------------------------------------------------
revoke all on all tables in schema public from anon;
revoke all on all tables in schema public from authenticated;
grant usage on schema public to authenticated;

-- Curriculum: read-only for students. Writes require service_role (SQL editor).
grant select on public.cefr_levels, public.modules, public.lessons,
                public.grammar_topics, public.vocabulary
  to authenticated;

-- Profiles: select + narrow insert/update (role and email are not grantable).
grant select on public.profiles to authenticated;
grant insert (id, email, full_name) on public.profiles to authenticated;
grant update (full_name, onboarding_completed) on public.profiles to authenticated;

-- Preferences and student-owned records.
grant select, insert, update           on public.student_preferences to authenticated;
grant select, insert, update, delete   on public.lesson_progress,
                                          public.student_vocabulary,
                                          public.vocabulary_reviews,
                                          public.conversations,
                                          public.conversation_messages,
                                          public.quiz_attempts,
                                          public.quiz_questions,
                                          public.quiz_answers,
                                          public.writing_submissions,
                                          public.speaking_attempts,
                                          public.listening_attempts,
                                          public.reading_attempts,
                                          public.daily_activity
  to authenticated;
grant select, insert, update           on public.learning_streaks to authenticated;

-- Achievements are awarded by server-side logic (service_role / RPC in Phase 9).
grant select on public.achievements to authenticated;

-- -----------------------------------------------------------------------------
-- profiles
-- -----------------------------------------------------------------------------
drop policy if exists "profiles_select_own" on public.profiles;
create policy "profiles_select_own"
  on public.profiles for select to authenticated
  using (id = (select auth.uid()));

drop policy if exists "profiles_insert_own" on public.profiles;
create policy "profiles_insert_own"
  on public.profiles for insert to authenticated
  with check (id = (select auth.uid()));

drop policy if exists "profiles_update_own" on public.profiles;
create policy "profiles_update_own"
  on public.profiles for update to authenticated
  using (id = (select auth.uid()))
  with check (id = (select auth.uid()));

-- -----------------------------------------------------------------------------
-- student_preferences
-- -----------------------------------------------------------------------------
drop policy if exists "preferences_manage_own" on public.student_preferences;
create policy "preferences_manage_own"
  on public.student_preferences for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

-- -----------------------------------------------------------------------------
-- Curriculum: published rows only, read-only
-- -----------------------------------------------------------------------------
drop policy if exists "cefr_levels_read_active" on public.cefr_levels;
create policy "cefr_levels_read_active"
  on public.cefr_levels for select to authenticated
  using (is_active);

drop policy if exists "modules_read_published" on public.modules;
create policy "modules_read_published"
  on public.modules for select to authenticated
  using (is_published);

drop policy if exists "lessons_read_published" on public.lessons;
create policy "lessons_read_published"
  on public.lessons for select to authenticated
  using (is_published);

drop policy if exists "grammar_topics_read_published" on public.grammar_topics;
create policy "grammar_topics_read_published"
  on public.grammar_topics for select to authenticated
  using (is_published);

drop policy if exists "vocabulary_read_published" on public.vocabulary;
create policy "vocabulary_read_published"
  on public.vocabulary for select to authenticated
  using (is_published);

-- -----------------------------------------------------------------------------
-- lesson_progress
-- -----------------------------------------------------------------------------
drop policy if exists "lesson_progress_manage_own" on public.lesson_progress;
create policy "lesson_progress_manage_own"
  on public.lesson_progress for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

-- -----------------------------------------------------------------------------
-- student_vocabulary
-- -----------------------------------------------------------------------------
drop policy if exists "student_vocabulary_manage_own" on public.student_vocabulary;
create policy "student_vocabulary_manage_own"
  on public.student_vocabulary for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

-- -----------------------------------------------------------------------------
-- vocabulary_reviews: must reference the caller's own student_vocabulary row
-- -----------------------------------------------------------------------------
drop policy if exists "vocabulary_reviews_manage_own" on public.vocabulary_reviews;
create policy "vocabulary_reviews_manage_own"
  on public.vocabulary_reviews for all to authenticated
  using (user_id = (select auth.uid()))
  with check (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.student_vocabulary sv
      where sv.id = student_vocabulary_id
        and sv.user_id = (select auth.uid())
    )
  );

-- -----------------------------------------------------------------------------
-- conversations
-- -----------------------------------------------------------------------------
drop policy if exists "conversations_manage_own" on public.conversations;
create policy "conversations_manage_own"
  on public.conversations for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

-- -----------------------------------------------------------------------------
-- conversation_messages: must belong to the caller's own conversation
-- -----------------------------------------------------------------------------
drop policy if exists "conversation_messages_manage_own" on public.conversation_messages;
create policy "conversation_messages_manage_own"
  on public.conversation_messages for all to authenticated
  using (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.conversations c
      where c.id = conversation_id
        and c.user_id = (select auth.uid())
    )
  )
  with check (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.conversations c
      where c.id = conversation_id
        and c.user_id = (select auth.uid())
    )
  );

-- -----------------------------------------------------------------------------
-- quiz_attempts
-- -----------------------------------------------------------------------------
drop policy if exists "quiz_attempts_manage_own" on public.quiz_attempts;
create policy "quiz_attempts_manage_own"
  on public.quiz_attempts for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

-- -----------------------------------------------------------------------------
-- quiz_questions: owned by the caller and attached to the caller's attempt
-- -----------------------------------------------------------------------------
drop policy if exists "quiz_questions_manage_own" on public.quiz_questions;
create policy "quiz_questions_manage_own"
  on public.quiz_questions for all to authenticated
  using (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.quiz_attempts a
      where a.id = attempt_id and a.user_id = (select auth.uid())
    )
  )
  with check (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.quiz_attempts a
      where a.id = attempt_id and a.user_id = (select auth.uid())
    )
  );

-- -----------------------------------------------------------------------------
-- quiz_answers
-- -----------------------------------------------------------------------------
drop policy if exists "quiz_answers_manage_own" on public.quiz_answers;
create policy "quiz_answers_manage_own"
  on public.quiz_answers for all to authenticated
  using (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.quiz_attempts a
      where a.id = attempt_id and a.user_id = (select auth.uid())
    )
  )
  with check (
    user_id = (select auth.uid())
    and exists (
      select 1 from public.quiz_attempts a
      where a.id = attempt_id and a.user_id = (select auth.uid())
    )
  );

-- -----------------------------------------------------------------------------
-- Writing / speaking / listening / reading attempts
-- -----------------------------------------------------------------------------
drop policy if exists "writing_submissions_manage_own" on public.writing_submissions;
create policy "writing_submissions_manage_own"
  on public.writing_submissions for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists "speaking_attempts_manage_own" on public.speaking_attempts;
create policy "speaking_attempts_manage_own"
  on public.speaking_attempts for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists "listening_attempts_manage_own" on public.listening_attempts;
create policy "listening_attempts_manage_own"
  on public.listening_attempts for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists "reading_attempts_manage_own" on public.reading_attempts;
create policy "reading_attempts_manage_own"
  on public.reading_attempts for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

-- -----------------------------------------------------------------------------
-- learning_streaks
-- -----------------------------------------------------------------------------
drop policy if exists "learning_streaks_select_own" on public.learning_streaks;
create policy "learning_streaks_select_own"
  on public.learning_streaks for select to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists "learning_streaks_insert_own" on public.learning_streaks;
create policy "learning_streaks_insert_own"
  on public.learning_streaks for insert to authenticated
  with check (user_id = (select auth.uid()));

drop policy if exists "learning_streaks_update_own" on public.learning_streaks;
create policy "learning_streaks_update_own"
  on public.learning_streaks for update to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

-- -----------------------------------------------------------------------------
-- daily_activity
-- -----------------------------------------------------------------------------
drop policy if exists "daily_activity_manage_own" on public.daily_activity;
create policy "daily_activity_manage_own"
  on public.daily_activity for all to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

-- -----------------------------------------------------------------------------
-- achievements: students can read their own badges only
-- -----------------------------------------------------------------------------
drop policy if exists "achievements_select_own" on public.achievements;
create policy "achievements_select_own"
  on public.achievements for select to authenticated
  using (user_id = (select auth.uid()));

-- -----------------------------------------------------------------------------
-- Trigger functions should not be callable by students
-- -----------------------------------------------------------------------------
revoke execute on function public.handle_new_user() from public, anon, authenticated;
revoke execute on function public.set_updated_at() from public, anon, authenticated;

-- Ask PostgREST to refresh its schema/privilege cache.
notify pgrst, 'reload schema';
