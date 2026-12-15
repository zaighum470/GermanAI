-- =============================================================================
-- GermanAI — 0001 initial schema
-- =============================================================================
-- Target: Supabase PostgreSQL 15+
--
-- Apply order:
--   1. database/migrations/0001_initial_schema.sql   (this file)
--   2. database/migrations/0002_rls_policies.sql
--
-- The schema is CEFR-driven: A1 and A2 curriculum rows live in modules /
-- lessons / grammar_topics / vocabulary and can later be extended with B1+
-- rows without changing the application tables.
-- =============================================================================

create extension if not exists pgcrypto;
create extension if not exists pg_trgm;

-- -----------------------------------------------------------------------------
-- Shared helpers
-- -----------------------------------------------------------------------------
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
  new.updated_at := now();
  return new;
end;
$$;

-- =============================================================================
-- 1. cefr_levels — reference data for learning levels
-- =============================================================================
create table if not exists public.cefr_levels (
  code        text primary key,
  name        text not null,
  description text not null default '',
  sort_order  smallint not null unique,
  is_active   boolean not null default true,
  created_at  timestamptz not null default now()
);

comment on table public.cefr_levels is
  'Reference data for CEFR levels. absolute_beginner maps to the start of the A1 curriculum.';

-- =============================================================================
-- 2. profiles — 1:1 with auth.users
-- =============================================================================
create table if not exists public.profiles (
  id                   uuid primary key references auth.users (id) on delete cascade,
  email                text not null default '',
  full_name            text not null default '' check (char_length(full_name) <= 120),
  role                 text not null default 'student' check (role in ('student', 'admin')),
  onboarding_completed boolean not null default false,
  created_at           timestamptz not null default now(),
  updated_at           timestamptz not null default now()
);

comment on table public.profiles is
  'Application profile for each authenticated user. Created automatically by the auth trigger.';

-- =============================================================================
-- 3. student_preferences — onboarding answers + personalisation
-- =============================================================================
create table if not exists public.student_preferences (
  user_id              uuid primary key references public.profiles (id) on delete cascade,
  native_language      text not null default 'english'
                       check (native_language in ('english', 'urdu', 'other')),
  current_level_code   text not null default 'absolute_beginner'
                       references public.cefr_levels (code),
  target_level_code    text not null default 'A2'
                       references public.cefr_levels (code),
  learning_goal        text not null default 'personal_development'
                       check (learning_goal in ('study', 'work', 'immigration', 'goethe_exam', 'personal_development')),
  daily_minutes        smallint not null default 15 check (daily_minutes in (15, 30, 45, 60)),
  explanation_language text not null default 'english'
                       check (explanation_language in ('english', 'urdu', 'both')),
  timezone             text not null default 'UTC',
  created_at           timestamptz not null default now(),
  updated_at           timestamptz not null default now()
);

-- =============================================================================
-- 4. modules — curriculum modules per level
-- =============================================================================
create table if not exists public.modules (
  id                uuid primary key default gen_random_uuid(),
  level_code        text not null references public.cefr_levels (code) on delete cascade,
  module_number     smallint not null check (module_number > 0),
  title             text not null,
  description       text not null default '',
  estimated_minutes integer not null default 0 check (estimated_minutes >= 0),
  sort_order        smallint not null default 1 check (sort_order > 0),
  is_published      boolean not null default false,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  unique (level_code, module_number)
);

create index if not exists modules_level_idx on public.modules (level_code, sort_order);

-- =============================================================================
-- 5. lessons — individual lessons inside a module
-- =============================================================================
create table if not exists public.lessons (
  id                uuid primary key default gen_random_uuid(),
  module_id         uuid not null references public.modules (id) on delete cascade,
  slug              text not null check (slug ~ '^[a-z0-9][a-z0-9-]*$'),
  title             text not null,
  lesson_type       text not null default 'grammar'
                    check (lesson_type in ('grammar', 'vocabulary', 'communication', 'practice', 'assessment')),
  summary           text not null default '',
  content           jsonb not null default '{}'::jsonb check (jsonb_typeof(content) = 'object'),
  estimated_minutes smallint not null default 10 check (estimated_minutes between 1 and 180),
  sort_order        smallint not null default 1 check (sort_order > 0),
  is_published      boolean not null default false,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  unique (module_id, slug)
);

create index if not exists lessons_module_idx on public.lessons (module_id, sort_order);

-- =============================================================================
-- 6. lesson_progress — per-student lesson completion
-- =============================================================================
create table if not exists public.lesson_progress (
  id                uuid primary key default gen_random_uuid(),
  user_id           uuid not null references public.profiles (id) on delete cascade,
  lesson_id         uuid not null references public.lessons (id) on delete cascade,
  status            text not null default 'in_progress'
                    check (status in ('in_progress', 'completed')),
  completion_percent smallint not null default 0 check (completion_percent between 0 and 100),
  score             smallint check (score between 0 and 100),
  time_spent_seconds integer not null default 0 check (time_spent_seconds >= 0),
  last_accessed_at  timestamptz not null default now(),
  completed_at      timestamptz,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  unique (user_id, lesson_id)
);

create index if not exists lesson_progress_user_idx on public.lesson_progress (user_id, status);
create index if not exists lesson_progress_lesson_idx on public.lesson_progress (lesson_id);

-- =============================================================================
-- 7. grammar_topics — catalogue of grammar lessons
-- =============================================================================
create table if not exists public.grammar_topics (
  id          uuid primary key default gen_random_uuid(),
  level_code  text not null references public.cefr_levels (code) on delete cascade,
  slug        text not null check (slug ~ '^[a-z0-9][a-z0-9-]*$'),
  title       text not null,
  description text not null default '',
  key_points  jsonb not null default '[]'::jsonb check (jsonb_typeof(key_points) = 'array'),
  sort_order  smallint not null default 1,
  is_published boolean not null default false,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  unique (level_code, slug)
);

create index if not exists grammar_topics_level_idx on public.grammar_topics (level_code, sort_order);

-- =============================================================================
-- 8. vocabulary — shared vocabulary catalogue
-- =============================================================================
create table if not exists public.vocabulary (
  id                    uuid primary key default gen_random_uuid(),
  level_code            text not null references public.cefr_levels (code) on delete cascade,
  category              text not null,
  german_word           text not null,
  article               text check (article in ('der', 'die', 'das')),
  plural_form           text,
  part_of_speech        text not null default 'noun'
                        check (part_of_speech in ('noun', 'verb', 'adjective', 'adverb', 'phrase',
                                                  'pronoun', 'preposition', 'conjunction', 'number', 'other')),
  english_meaning       text not null,
  urdu_meaning          text not null default '',
  example_sentence      text not null default '',
  example_translation_en text not null default '',
  example_translation_ur text not null default '',
  audio_url             text,
  is_published          boolean not null default true,
  created_at            timestamptz not null default now(),
  updated_at            timestamptz not null default now()
);

create unique index if not exists vocabulary_unique_word_idx
  on public.vocabulary (level_code, lower(german_word), coalesce(article, ''));
create index if not exists vocabulary_level_category_idx on public.vocabulary (level_code, category);
create index if not exists vocabulary_word_trgm_idx
  on public.vocabulary using gin (german_word gin_trgm_ops);
create index if not exists vocabulary_english_trgm_idx
  on public.vocabulary using gin (english_meaning gin_trgm_ops);

-- =============================================================================
-- 9. student_vocabulary — SM-2 scheduling state per student and word
-- =============================================================================
create table if not exists public.student_vocabulary (
  id               uuid primary key default gen_random_uuid(),
  user_id          uuid not null references public.profiles (id) on delete cascade,
  vocabulary_id    uuid not null references public.vocabulary (id) on delete cascade,
  status           text not null default 'learning' check (status in ('learning', 'learned')),
  is_favorite      boolean not null default false,
  ease_factor      numeric(4, 2) not null default 2.50 check (ease_factor between 1.30 and 3.00),
  interval_days    integer not null default 0 check (interval_days >= 0),
  repetitions      integer not null default 0 check (repetitions >= 0),
  lapses           integer not null default 0 check (lapses >= 0),
  due_at           timestamptz not null default now(),
  last_reviewed_at timestamptz,
  created_at       timestamptz not null default now(),
  updated_at       timestamptz not null default now(),
  unique (user_id, vocabulary_id)
);

create index if not exists student_vocabulary_due_idx on public.student_vocabulary (user_id, due_at);
create index if not exists student_vocabulary_status_idx on public.student_vocabulary (user_id, status);

-- =============================================================================
-- 10. vocabulary_reviews — SM-2 review log
-- =============================================================================
create table if not exists public.vocabulary_reviews (
  id                     uuid primary key default gen_random_uuid(),
  student_vocabulary_id  uuid not null references public.student_vocabulary (id) on delete cascade,
  user_id                uuid not null references public.profiles (id) on delete cascade,
  quality                smallint not null check (quality between 0 and 5),
  previous_interval_days integer not null default 0 check (previous_interval_days >= 0),
  interval_days_after    integer not null check (interval_days_after >= 0),
  ease_factor_after      numeric(4, 2) not null check (ease_factor_after between 1.30 and 3.00),
  reviewed_at            timestamptz not null default now()
);

create index if not exists vocabulary_reviews_user_idx
  on public.vocabulary_reviews (user_id, reviewed_at desc);

-- =============================================================================
-- 11. conversations — AI conversation and tutor threads
-- =============================================================================
create table if not exists public.conversations (
  id                uuid primary key default gen_random_uuid(),
  user_id           uuid not null references public.profiles (id) on delete cascade,
  conversation_type text not null default 'scenario'
                    check (conversation_type in ('scenario', 'tutor')),
  level_code        text not null references public.cefr_levels (code),
  scenario_slug     text,
  title             text not null,
  summary           text not null default '',
  status            text not null default 'active' check (status in ('active', 'archived')),
  last_message_at   timestamptz,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now()
);

create index if not exists conversations_user_idx
  on public.conversations (user_id, updated_at desc);

-- =============================================================================
-- 12. conversation_messages — thread messages + inline corrections
-- =============================================================================
create table if not exists public.conversation_messages (
  id              uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversations (id) on delete cascade,
  user_id         uuid not null references public.profiles (id) on delete cascade,
  role            text not null check (role in ('user', 'assistant')),
  content         text not null check (char_length(content) between 1 and 8000),
  corrections     jsonb not null default '[]'::jsonb check (jsonb_typeof(corrections) = 'array'),
  created_at      timestamptz not null default now()
);

create index if not exists conversation_messages_thread_idx
  on public.conversation_messages (conversation_id, created_at);

-- =============================================================================
-- 13. quiz_attempts — quiz / placement / mock exam sessions
-- =============================================================================
create table if not exists public.quiz_attempts (
  id              uuid primary key default gen_random_uuid(),
  user_id         uuid not null references public.profiles (id) on delete cascade,
  level_code      text references public.cefr_levels (code),
  quiz_type       text not null
                  check (quiz_type in ('grammar', 'vocabulary', 'sentence_formation', 'translation',
                                       'fill_blank', 'multiple_choice', 'word_matching', 'reading',
                                       'listening', 'placement', 'mock_exam')),
  category        text,
  total_questions smallint not null default 0 check (total_questions >= 0),
  correct_answers smallint not null default 0 check (correct_answers >= 0),
  score_percent   numeric(5, 2) not null default 0 check (score_percent between 0 and 100),
  status          text not null default 'in_progress'
                  check (status in ('in_progress', 'completed', 'abandoned')),
  started_at      timestamptz not null default now(),
  completed_at    timestamptz,
  created_at      timestamptz not null default now(),
  updated_at      timestamptz not null default now()
);

create index if not exists quiz_attempts_user_idx
  on public.quiz_attempts (user_id, created_at desc);

-- =============================================================================
-- 14. quiz_questions — question definitions for an attempt
-- =============================================================================
create table if not exists public.quiz_questions (
  id             uuid primary key default gen_random_uuid(),
  attempt_id     uuid not null references public.quiz_attempts (id) on delete cascade,
  user_id        uuid not null references public.profiles (id) on delete cascade,
  question_type  text not null
                 check (question_type in ('multiple_choice', 'true_false', 'fill_blank',
                                          'short_answer', 'translate', 'matching')),
  prompt         text not null,
  options        jsonb not null default '[]'::jsonb check (jsonb_typeof(options) = 'array'),
  correct_answer text not null,
  explanation    text not null default '',
  points         smallint not null default 1 check (points between 1 and 10),
  sort_order     smallint not null default 1,
  created_at     timestamptz not null default now(),
  unique (attempt_id, sort_order)
);

create index if not exists quiz_questions_attempt_idx on public.quiz_questions (attempt_id, sort_order);

-- =============================================================================
-- 15. quiz_answers — student answers + grading
-- =============================================================================
create table if not exists public.quiz_answers (
  id            uuid primary key default gen_random_uuid(),
  question_id   uuid not null references public.quiz_questions (id) on delete cascade,
  attempt_id    uuid not null references public.quiz_attempts (id) on delete cascade,
  user_id       uuid not null references public.profiles (id) on delete cascade,
  answer_text   text not null default '',
  is_correct    boolean not null default false,
  points_earned numeric(4, 2) not null default 0 check (points_earned >= 0),
  ai_feedback   text,
  answered_at   timestamptz not null default now(),
  unique (question_id)
);

create index if not exists quiz_answers_attempt_idx on public.quiz_answers (attempt_id);

-- =============================================================================
-- 16. writing_submissions — AI-evaluated writing tasks
-- =============================================================================
create table if not exists public.writing_submissions (
  id                   uuid primary key default gen_random_uuid(),
  user_id              uuid not null references public.profiles (id) on delete cascade,
  level_code           text not null references public.cefr_levels (code),
  task_type            text not null,
  prompt               text not null default '',
  content              text not null check (char_length(content) between 1 and 5000),
  word_count           smallint not null default 0 check (word_count >= 0),
  ai_feedback          jsonb not null default '{}'::jsonb check (jsonb_typeof(ai_feedback) = 'object'),
  estimated_cefr_level text references public.cefr_levels (code),
  score                smallint check (score between 0 and 100),
  status               text not null default 'pending'
                       check (status in ('pending', 'evaluated', 'failed')),
  created_at           timestamptz not null default now(),
  updated_at           timestamptz not null default now()
);

create index if not exists writing_submissions_user_idx
  on public.writing_submissions (user_id, created_at desc);

-- =============================================================================
-- 17. speaking_attempts — STT transcript + grammar feedback + pronunciation
-- =============================================================================
create table if not exists public.speaking_attempts (
  id                      uuid primary key default gen_random_uuid(),
  user_id                 uuid not null references public.profiles (id) on delete cascade,
  level_code              text not null references public.cefr_levels (code),
  exercise_type           text not null,
  prompt_text             text not null,
  expected_text           text not null default '',
  audio_duration_seconds  numeric(6, 2) check (audio_duration_seconds between 0 and 300),
  transcript              text,
  stt_provider            text,
  grammar_feedback        jsonb not null default '{}'::jsonb check (jsonb_typeof(grammar_feedback) = 'object'),
  pronunciation_score     numeric(5, 2) check (pronunciation_score between 0 and 100),
  pronunciation_provider  text,
  pronunciation_details   jsonb not null default '{}'::jsonb check (jsonb_typeof(pronunciation_details) = 'object'),
  score                   smallint check (score between 0 and 100),
  created_at              timestamptz not null default now()
);

create index if not exists speaking_attempts_user_idx
  on public.speaking_attempts (user_id, created_at desc);

-- =============================================================================
-- 18. listening_attempts — exercise snapshot, answers, score
-- =============================================================================
create table if not exists public.listening_attempts (
  id             uuid primary key default gen_random_uuid(),
  user_id        uuid not null references public.profiles (id) on delete cascade,
  level_code     text not null references public.cefr_levels (code),
  exercise_title text not null,
  transcript     text not null,
  questions      jsonb not null default '[]'::jsonb check (jsonb_typeof(questions) = 'array'),
  answers        jsonb not null default '[]'::jsonb check (jsonb_typeof(answers) = 'array'),
  score_percent  numeric(5, 2) not null default 0 check (score_percent between 0 and 100),
  completed_at   timestamptz not null default now(),
  created_at     timestamptz not null default now()
);

create index if not exists listening_attempts_user_idx
  on public.listening_attempts (user_id, created_at desc);

-- =============================================================================
-- 19. reading_attempts — passage snapshot, answers, score
-- =============================================================================
create table if not exists public.reading_attempts (
  id             uuid primary key default gen_random_uuid(),
  user_id        uuid not null references public.profiles (id) on delete cascade,
  level_code     text not null references public.cefr_levels (code),
  passage_title  text not null,
  passage_text   text not null,
  questions      jsonb not null default '[]'::jsonb check (jsonb_typeof(questions) = 'array'),
  answers        jsonb not null default '[]'::jsonb check (jsonb_typeof(answers) = 'array'),
  score_percent  numeric(5, 2) not null default 0 check (score_percent between 0 and 100),
  completed_at   timestamptz not null default now(),
  created_at     timestamptz not null default now()
);

create index if not exists reading_attempts_user_idx
  on public.reading_attempts (user_id, created_at desc);

-- =============================================================================
-- 20. learning_streaks — one row per student
-- =============================================================================
create table if not exists public.learning_streaks (
  user_id            uuid primary key references public.profiles (id) on delete cascade,
  current_streak     integer not null default 0 check (current_streak >= 0),
  longest_streak     integer not null default 0 check (longest_streak >= 0),
  total_active_days  integer not null default 0 check (total_active_days >= 0),
  last_activity_date date,
  updated_at         timestamptz not null default now(),
  constraint learning_streaks_longest_gte_current check (longest_streak >= current_streak)
);

-- =============================================================================
-- 21. daily_activity — aggregated activity per student per day
-- =============================================================================
create table if not exists public.daily_activity (
  id                  uuid primary key default gen_random_uuid(),
  user_id             uuid not null references public.profiles (id) on delete cascade,
  activity_date       date not null default current_date,
  minutes_spent       smallint not null default 0 check (minutes_spent >= 0),
  xp                  integer not null default 0 check (xp >= 0),
  lessons_completed   smallint not null default 0 check (lessons_completed >= 0),
  quizzes_completed   smallint not null default 0 check (quizzes_completed >= 0),
  vocabulary_reviewed smallint not null default 0 check (vocabulary_reviewed >= 0),
  created_at          timestamptz not null default now(),
  updated_at          timestamptz not null default now(),
  unique (user_id, activity_date)
);

-- =============================================================================
-- 22. achievements — badges earned by a student
-- =============================================================================
create table if not exists public.achievements (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references public.profiles (id) on delete cascade,
  code        text not null,
  title       text not null,
  description text not null default '',
  earned_at   timestamptz not null default now(),
  unique (user_id, code)
);

create index if not exists achievements_user_idx on public.achievements (user_id, earned_at desc);

-- =============================================================================
-- Reference data (required before the auth trigger can create preferences)
-- =============================================================================
insert into public.cefr_levels (code, name, description, sort_order, is_active)
values
  ('absolute_beginner', 'Absolute Beginner',
   'No prior German knowledge. Starts at the beginning of the A1 curriculum.', 0, true),
  ('A1', 'A1 — Beginner',
   'CEFR A1: understand and use familiar everyday expressions and very basic phrases.', 1, true),
  ('A2', 'A2 — Elementary',
   'CEFR A2: understand sentences and frequently used expressions on familiar topics.', 2, true)
on conflict (code) do update
  set name = excluded.name,
      description = excluded.description,
      sort_order = excluded.sort_order,
      is_active = excluded.is_active;

-- =============================================================================
-- New-user bootstrap: profile + preferences + streak row
-- =============================================================================
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
begin
  insert into public.profiles (id, email, full_name)
  values (
    new.id,
    coalesce(new.email, ''),
    left(coalesce(new.raw_user_meta_data ->> 'full_name', ''), 120)
  )
  on conflict (id) do nothing;

  insert into public.student_preferences (user_id)
  values (new.id)
  on conflict (user_id) do nothing;

  insert into public.learning_streaks (user_id)
  values (new.id)
  on conflict (user_id) do nothing;

  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- =============================================================================
-- updated_at triggers
-- =============================================================================
do $$
declare
  target_table text;
begin
  foreach target_table in array array[
    'profiles', 'student_preferences', 'modules', 'lessons', 'grammar_topics',
    'vocabulary', 'student_vocabulary', 'conversations', 'quiz_attempts',
    'writing_submissions', 'learning_streaks', 'daily_activity'
  ]
  loop
    execute format('drop trigger if exists set_updated_at on public.%I', target_table);
    execute format(
      'create trigger set_updated_at before update on public.%I
       for each row execute function public.set_updated_at()',
      target_table
    );
  end loop;
end;
$$;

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

-- =============================================================================
-- GermanAI — 0003 learning functions (activity, streaks, achievements)
-- =============================================================================
-- Run AFTER 0002_rls_policies.sql.
--
-- Why SQL functions?
--   * Recording study activity touches two tables (daily_activity and
--     learning_streaks). Doing it client-side would race when a student opens
--     the app in two tabs. The functions below run in a single transaction and
--     lock the streak row.
--   * Achievements are awarded from aggregate counts. Students can only SELECT
--     their badges; the security-definer functions insert them server-side.
--
-- Security:
--   * Both functions are SECURITY DEFINER with a fixed search_path, and every
--     statement is scoped to auth.uid(). A student can never write another
--     student's rows.
--   * EXECUTE is granted to `authenticated` only and revoked from `public`/`anon`.
-- =============================================================================

-- -----------------------------------------------------------------------------
-- record_study_activity
-- -----------------------------------------------------------------------------
-- Adds today's (or a supplied date's) study deltas, updates the streak, and
-- returns the refreshed streak plus today's totals.
--
-- The local calendar day is derived from the student's preferred timezone, so
-- "today" means today where the student lives, not in UTC.
-- -----------------------------------------------------------------------------
create or replace function public.record_study_activity(
  p_minutes       integer default 0,
  p_xp            integer default 0,
  p_lessons       integer default 0,
  p_quizzes       integer default 0,
  p_vocabulary    integer default 0,
  p_activity_date date default null
)
returns table (
  current_streak      integer,
  longest_streak      integer,
  total_active_days   integer,
  last_activity_date  date,
  minutes_today       integer,
  xp_today            integer,
  lessons_today       integer,
  quizzes_today       integer,
  vocabulary_today    integer
)
language plpgsql
security definer
set search_path = public
as $$
declare
  v_user          uuid := auth.uid();
  v_date          date;
  v_timezone      text;
  v_minutes       integer := greatest(0, least(coalesce(p_minutes, 0), 600));
  v_xp            integer := greatest(0, least(coalesce(p_xp, 0), 5000));
  v_lessons       integer := greatest(0, least(coalesce(p_lessons, 0), 50));
  v_quizzes       integer := greatest(0, least(coalesce(p_quizzes, 0), 50));
  v_vocabulary    integer := greatest(0, least(coalesce(p_vocabulary, 0), 500));
  v_streak        public.learning_streaks%rowtype;
  v_activity      public.daily_activity%rowtype;
  v_new_streak    integer;
  v_longest       integer;
  v_total_days    integer;
begin
  if v_user is null then
    raise exception 'Authentication required' using errcode = '42501';
  end if;

  -- Resolve the local date. Invalid timezone data falls back to UTC safely.
  if p_activity_date is not null then
    v_date := p_activity_date;
  else
    select sp.timezone into v_timezone
      from public.student_preferences sp
     where sp.user_id = v_user;

    if v_timezone is not null and v_timezone <> '' then
      begin
        v_date := (now() at time zone v_timezone)::date;
      exception when others then
        v_date := current_date;
      end;
    else
      v_date := current_date;
    end if;
  end if;

  if v_date > current_date + 1 then
    raise exception 'Activity date cannot be in the future' using errcode = '22007';
  end if;

  -- Ensure the streak row exists (normally created by the sign-up trigger).
  insert into public.learning_streaks (user_id)
  values (v_user)
  on conflict (user_id) do nothing;

  select *
    into v_streak
    from public.learning_streaks
   where user_id = v_user
   for update;

  v_new_streak := v_streak.current_streak;
  v_longest := v_streak.longest_streak;
  v_total_days := v_streak.total_active_days;

  if v_streak.last_activity_date is null then
    v_new_streak := 1;
    v_longest := greatest(v_longest, v_new_streak);
    v_total_days := v_total_days + 1;
  elsif v_date = v_streak.last_activity_date then
    -- Same day: the streak is unchanged, only today's totals grow.
    null;
  elsif v_date = v_streak.last_activity_date + 1 then
    v_new_streak := v_streak.current_streak + 1;
    v_longest := greatest(v_longest, v_new_streak);
    v_total_days := v_total_days + 1;
  elsif v_date > v_streak.last_activity_date then
    -- A gap of more than one day starts a fresh streak.
    v_new_streak := 1;
    v_longest := greatest(v_longest, v_new_streak);
    v_total_days := v_total_days + 1;
  else
    -- Back-dated activity counts towards totals but never rewrites the streak.
    null;
  end if;

  update public.learning_streaks
     set current_streak = v_new_streak,
         longest_streak = v_longest,
         total_active_days = v_total_days,
         last_activity_date = greatest(
           coalesce(v_streak.last_activity_date, v_date), v_date
         ),
         updated_at = now()
   where user_id = v_user;

  insert into public.daily_activity (
    user_id, activity_date, minutes_spent, xp, lessons_completed,
    quizzes_completed, vocabulary_reviewed
  )
  values (
    v_user, v_date, v_minutes, v_xp, v_lessons, v_quizzes, v_vocabulary
  )
  on conflict (user_id, activity_date) do update
    set minutes_spent       = public.daily_activity.minutes_spent + excluded.minutes_spent,
        xp                  = public.daily_activity.xp + excluded.xp,
        lessons_completed   = public.daily_activity.lessons_completed + excluded.lessons_completed,
        quizzes_completed   = public.daily_activity.quizzes_completed + excluded.quizzes_completed,
        vocabulary_reviewed = public.daily_activity.vocabulary_reviewed + excluded.vocabulary_reviewed,
        updated_at          = now()
  returning * into v_activity;

  return query
    select v_new_streak,
           v_longest,
           v_total_days,
           greatest(coalesce(v_streak.last_activity_date, v_date), v_date),
           -- daily_activity counters are smallint; the function returns integer.
           -- Without the casts PostgreSQL rejects the call at runtime with
           -- "structure of query does not match function result type" (42804).
           v_activity.minutes_spent::integer,
           v_activity.xp::integer,
           v_activity.lessons_completed::integer,
           v_activity.quizzes_completed::integer,
           v_activity.vocabulary_reviewed::integer;
end;
$$;

comment on function public.record_study_activity(integer, integer, integer, integer, integer, date)
  is 'Atomically records study activity and updates the caller''s streak and daily totals.';

-- -----------------------------------------------------------------------------
-- refresh_achievements
-- -----------------------------------------------------------------------------
-- Awards any badges the caller has newly earned and returns how many were new.
-- Safe to call after every learning action; duplicates are ignored.
-- -----------------------------------------------------------------------------
create or replace function public.refresh_achievements()
returns integer
language plpgsql
security definer
set search_path = public
as $$
declare
  v_user              uuid := auth.uid();
  v_before            integer;
  v_after             integer;
  v_lessons           integer := 0;
  v_quizzes           integer := 0;
  v_quiz_average      numeric := 0;
  v_placement         integer := 0;
  v_mock_exams        integer := 0;
  v_vocab             integer := 0;
  v_writing           integer := 0;
  v_speaking          integer := 0;
  v_reading           integer := 0;
  v_listening         integer := 0;
  v_conversations     integer := 0;
  v_xp                integer := 0;
  v_streak            integer := 0;
begin
  if v_user is null then
    raise exception 'Authentication required' using errcode = '42501';
  end if;

  select count(*) into v_before from public.achievements where user_id = v_user;

  select count(*) into v_lessons
    from public.lesson_progress
   where user_id = v_user and status = 'completed';

  select count(*), coalesce(avg(score_percent), 0)
    into v_quizzes, v_quiz_average
    from public.quiz_attempts
   where user_id = v_user and status = 'completed';

  select count(*) into v_placement
    from public.quiz_attempts
   where user_id = v_user and status = 'completed' and quiz_type = 'placement';

  select count(*) into v_mock_exams
    from public.quiz_attempts
   where user_id = v_user and status = 'completed' and quiz_type = 'mock_exam';

  select count(*) into v_vocab from public.student_vocabulary where user_id = v_user;
  select count(*) into v_writing from public.writing_submissions where user_id = v_user;
  select count(*) into v_speaking from public.speaking_attempts where user_id = v_user;
  select count(*) into v_reading from public.reading_attempts where user_id = v_user;
  select count(*) into v_listening from public.listening_attempts where user_id = v_user;
  select count(*) into v_conversations from public.conversations where user_id = v_user;

  select coalesce(sum(xp), 0) into v_xp
    from public.daily_activity
   where user_id = v_user;

  select coalesce(current_streak, 0) into v_streak
    from public.learning_streaks
   where user_id = v_user;

  -- Lessons ------------------------------------------------------------------
  if v_lessons >= 1 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'first_lesson', 'First Steps', 'Complete your first lesson.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_lessons >= 5 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'lessons_5', 'Getting Going', 'Complete five lessons.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_lessons >= 10 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'lessons_10', 'Ten Lessons Strong', 'Complete ten lessons.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_lessons >= 25 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'lessons_25', 'Curriculum Explorer', 'Complete twenty-five lessons.')
    on conflict (user_id, code) do nothing;
  end if;

  -- Quizzes ------------------------------------------------------------------
  if v_quizzes >= 1 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'quiz_first', 'Quiz Rookie', 'Finish your first quiz.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_quizzes >= 10 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'quiz_10', 'Quiz Regular', 'Finish ten quizzes.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_quizzes >= 3 and v_quiz_average >= 85 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'quiz_ace', 'Quiz Ace', 'Average 85% or more across three quizzes.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_placement >= 1 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'placement_done', 'Level Check', 'Complete a placement test.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_mock_exams >= 1 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'mock_exam_done', 'Exam Practice', 'Complete a mock exam.')
    on conflict (user_id, code) do nothing;
  end if;

  -- Streaks ------------------------------------------------------------------
  if v_streak >= 3 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'streak_3', 'Three-Day Streak', 'Study three days in a row.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_streak >= 7 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'streak_7', 'Week Warrior', 'Study seven days in a row.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_streak >= 30 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'streak_30', 'Monthly Momentum', 'Study thirty days in a row.')
    on conflict (user_id, code) do nothing;
  end if;

  -- Vocabulary ---------------------------------------------------------------
  if v_vocab >= 10 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'vocab_10', 'Word Collector', 'Save ten words to your vocabulary.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_vocab >= 50 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'vocab_50', 'Vocabulary Builder', 'Save fifty words to your vocabulary.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_vocab >= 100 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'vocab_100', 'Lexicon Pro', 'Save one hundred words to your vocabulary.')
    on conflict (user_id, code) do nothing;
  end if;

  -- Skills -------------------------------------------------------------------
  if v_writing >= 1 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'writing_first', 'First Draft', 'Submit your first piece of writing.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_speaking >= 1 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'speaking_first', 'Speaking Up', 'Complete your first speaking exercise.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_reading >= 1 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'reading_first', 'Reading Explorer', 'Finish your first reading exercise.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_listening >= 1 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'listening_first', 'Active Listener', 'Finish your first listening exercise.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_conversations >= 1 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'conversation_first', 'Conversation Starter', 'Start your first AI conversation.')
    on conflict (user_id, code) do nothing;
  end if;

  -- Experience ---------------------------------------------------------------
  if v_xp >= 100 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'xp_100', '100 XP', 'Earn one hundred experience points.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_xp >= 500 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'xp_500', '500 XP', 'Earn five hundred experience points.')
    on conflict (user_id, code) do nothing;
  end if;
  if v_xp >= 1000 then
    insert into public.achievements (user_id, code, title, description)
    values (v_user, 'xp_1000', '1000 XP', 'Earn one thousand experience points.')
    on conflict (user_id, code) do nothing;
  end if;

  select count(*) into v_after from public.achievements where user_id = v_user;
  return greatest(v_after - v_before, 0);
end;
$$;

comment on function public.refresh_achievements()
  is 'Awards newly earned badges for the caller and returns the number of new badges.';

-- -----------------------------------------------------------------------------
-- Execution privileges
-- -----------------------------------------------------------------------------
revoke execute on function public.record_study_activity(integer, integer, integer, integer, integer, date)
  from public, anon;
revoke execute on function public.refresh_achievements() from public, anon;

grant execute on function public.record_study_activity(integer, integer, integer, integer, integer, date)
  to authenticated;
grant execute on function public.refresh_achievements() to authenticated;

-- Ask PostgREST to expose the new RPCs immediately.
notify pgrst, 'reload schema';

-- =============================================================================
-- GermanAI A1 curriculum seed
-- =============================================================================
-- Generated by scripts/build_seed_sql.py -- do not edit by hand.
-- Source: curriculum/a1/ (reviewed JSON).
--
-- Contents: 7 modules, 28 lessons,
--           80 vocabulary items, 12 grammar topics.
--
-- Apply after database/migrations/0001_initial_schema.sql and
-- 0002_rls_policies.sql, in the Supabase SQL editor. The script is idempotent:
-- re-running it updates authored content in place without touching learner data.
--
-- The seed uses only the Postgres connection of the SQL editor. The deployed
-- Streamlit app never needs a service-role key.
-- =============================================================================

begin;

-- Reference level (also seeded by migration 0001).
insert into public.cefr_levels (code, name, description, sort_order, is_active)
values ('A1', 'A1 - Beginner', 'CEFR A1: everyday expressions and very basic phrases.', 1, true)
on conflict (code) do update
  set name = excluded.name,
      description = excluded.description,
      sort_order = excluded.sort_order,
      is_active = true;

-- ---------------------------------------------------------------------------
-- Modules
-- ---------------------------------------------------------------------------
insert into public.modules
  (level_code, module_number, title, description, estimated_minutes, sort_order, is_published)
values
  ('A1', 1, 'German Fundamentals', 'Sounds, greetings, numbers and the first sentences about where you come from.', 48, 1, true),
  ('A1', 2, 'Basic Grammar', 'Pronouns, sein and haben, regular verbs and your first questions.', 48, 2, true),
  ('A1', 3, 'Nouns and Articles', 'Gender, ein/eine, plurals, possessives and kein.', 48, 3, true),
  ('A1', 4, 'Sentence Formation', 'Word order, negation, the accusative and modal verbs.', 48, 4, true),
  ('A1', 5, 'Everyday German', 'Family, food, shopping, time and weather — the vocabulary of daily life.', 48, 5, true),
  ('A1', 6, 'Basic Communication', 'Real-life conversations: introductions, directions, restaurants and appointments.', 48, 6, true),
  ('A1', 7, 'A1 Practice', 'Mixed practice for reading, listening, writing, speaking and the A1 mock exam.', 48, 7, true)
on conflict (level_code, module_number) do update
  set title = excluded.title,
      description = excluded.description,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 1: German Fundamentals
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a1-m1-alphabet', 'Alphabet and sounds', 'communication', 'Learn the German alphabet and the letter combinations that sound different from English.', $ga${"objectives":["Say the German alphabet.","Pronounce ä, ö, ü and ß.","Read common letter combinations like ei, ie, ch and sch."],"explanation":{"en":"German spelling is friendly: once you know the sounds, you can pronounce almost any word. The umlauts change the vowel, and ß is simply a sharp 's'.","ur":"اس سبق میں آپ جرمن حروف تہجی اور آوازیں سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Letter + sound → word","rules":[{"title":"Vowels with umlauts","detail_en":"ä sounds like 'e' in bed, ö like the 'u' in French 'tu', ü like 'ee' with rounded lips.","detail_ur":""},{"title":"ei and ie","detail_en":"'ei' sounds like 'eye' (Wein), 'ie' sounds like 'ee' (sieben).","detail_ur":""},{"title":"Special consonants","detail_en":"w sounds like English 'v', v like 'f', z like 'ts', and ß like a sharp 's'.","detail_ur":""}],"examples":[{"de":"Straße","en":"street","ur":"سڑک","kind":"positive"},{"de":"schön","en":"beautiful / nice","ur":"خوبصورت","kind":"positive"},{"de":"Wein","en":"wine","ur":"شراب","kind":"positive"},{"de":"sieben","en":"seven","ur":"سات","kind":"positive"},{"de":"Zug","en":"train","ur":"ٹرین","kind":"positive"}],"common_mistakes":[{"wrong":"Ich heiße Zara.","right":"In German, 'z' is pronounced 'ts', so 'Zara' starts with a 'ts' sound.","why_en":"جرمن میں z کا تلفظ 'تس' ہوتا ہے۔","why_ur":""},{"wrong":"Die Straße ist lang.","right":"Use ß for a sharp s; the vowel before it is usually long.","why_en":"ß تیز 'س' کی آواز دیتا ہے۔","why_ur":""}],"exercises":[{"type":"multiple_choice","prompt":"Which word contains the sound 'eye'?","answer":"Wein","explanation":"'ei' is pronounced like 'eye'."},{"type":"fill_blank","prompt":"Complete: Ich wohne in einer großen ___ (street).","answer":"Straße","explanation":"Straße is written with ß after a long vowel."},{"type":"short_answer","prompt":"How do you pronounce the letter 'z' in German?","answer":"ts","explanation":"German z is an affricate, like 'ts' in cats."}],"summary_en":"Learn the German alphabet and the letter combinations that sound different from English.","summary_ur":"خلاصہ: جرمن حروف تہجی اور آوازیں۔"}$ga$::jsonb, 12, 1, true),
    ('a1-m1-greetings', 'Greetings and farewells', 'communication', 'Greet people formally and informally at the right time of day.', $ga${"objectives":["Use 'Hallo', 'Guten Morgen', 'Guten Tag' and 'Guten Abend'.","Choose between du and Sie.","Say goodbye in formal and informal situations."],"explanation":{"en":"A greeting depends on the time of day and on how well you know the person. In shops and offices, use the formal form with Sie.","ur":"اس سبق میں آپ جرمن میں سلام اور الوداع سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Guten + time of day / Hallo + first name","rules":[{"title":"Formal vs informal","detail_en":"Use 'Sie' with strangers, officials and older people. Use 'du' with friends, family and children.","detail_ur":""},{"title":"Time of day","detail_en":"Morgen until about 11:00, Tag until about 18:00, Abend after that. 'Gute Nacht' is only for bedtime.","detail_ur":""}],"examples":[{"de":"Guten Morgen, Frau Weber.","en":"Good morning, Ms Weber.","ur":"صبح بخیر، محترمہ ویبر۔","kind":"positive"},{"de":"Hallo Ben, wie geht's?","en":"Hi Ben, how are you? (informal)","ur":"ہیلو بین، کیسے ہو؟","kind":"positive"},{"de":"Auf Wiedersehen!","en":"Goodbye! (formal)","ur":"خدا حافظ!","kind":"positive"},{"de":"Tschüss, bis morgen!","en":"Bye, see you tomorrow! (informal)","ur":"الوداع، کل ملتے ہیں!","kind":"positive"}],"common_mistakes":[{"wrong":"Gute Nacht, Herr Klein!","right":"Guten Tag, Herr Klein!","why_en":"'Gute Nacht' is only used before sleeping, not when leaving an office.","why_ur":"رات کو سوتے وقت 'Gute Nacht' کہتے ہیں، دن میں نہیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"It is 09:00. Which greeting fits a shop assistant?","answer":"Guten Morgen","explanation":"Before about 11:00, use Guten Morgen."},{"type":"fill_blank","prompt":"Formal goodbye: Auf ___!","answer":"Wiedersehen","explanation":"Auf Wiedersehen is the standard formal goodbye."},{"type":"short_answer","prompt":"Which pronoun do you use with a stranger: du or Sie?","answer":"Sie","explanation":"Strangers are addressed formally with Sie."}],"summary_en":"Greet people formally and informally at the right time of day.","summary_ur":"خلاصہ: جرمن میں سلام اور الوداع۔"}$ga$::jsonb, 12, 2, true),
    ('a1-m1-numbers', 'Numbers and prices', 'vocabulary', 'Count from 0 to 100 and understand prices in a shop.', $ga${"objectives":["Count from 0 to 20.","Build numbers like 21 and 47.","Ask and understand how much something costs."],"explanation":{"en":"German numbers above 20 put the small number first: 21 is 'einundzwanzig' (one-and-twenty). Prices use 'Euro' and 'Cent'.","ur":"اس سبق میں آپ جرمن گنتی اور قیمتیں سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"unit + und + ten","rules":[{"title":"Teens","detail_en":"13 to 19 end in -zehn: dreizehn, vierzehn, fünfzehn.","detail_ur":""},{"title":"Tens","detail_en":"20 zwanzig, 30 dreißig, 40 vierzig, 50 fünfzig, 60 sechzig, 70 siebzig, 80 achtzig, 90 neunzig, 100 hundert.","detail_ur":""},{"title":"Prices","detail_en":"Say 'drei Euro fünfzig'. In writing: 3,50 €.","detail_ur":""}],"examples":[{"de":"einundzwanzig","en":"twenty-one","ur":"اکیس","kind":"positive"},{"de":"siebenundvierzig","en":"forty-seven","ur":"سینتالیس","kind":"positive"},{"de":"Was kostet das Brot?","en":"How much does the bread cost?","ur":"روٹی کی قیمت کتنی ہے؟","kind":"positive"},{"de":"Das kostet drei Euro fünfzig.","en":"That costs three euros fifty.","ur":"اس کی قیمت ساڑھے تین یورو ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe zwanzigundfünf.","right":"Ich habe fünfundzwanzig.","why_en":"Above 20, the unit comes first: fünf + und + zwanzig.","why_ur":"بیس کے بعد چھوٹا عدد پہلے آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which number is 34?","answer":"vierunddreißig","explanation":"34 = vier + und + dreißig."},{"type":"fill_blank","prompt":"Write 67 in German: ___","answer":"siebenundsechzig","explanation":"7 + und + 60."},{"type":"short_answer","prompt":"How do you say 12?","answer":"zwölf","explanation":"12 is irregular: zwölf."}],"summary_en":"Count from 0 to 100 and understand prices in a shop.","summary_ur":"خلاصہ: جرمن گنتی اور قیمتیں۔"}$ga$::jsonb, 12, 3, true),
    ('a1-m1-countries', 'Countries, languages and origin', 'communication', 'Say where you come from, where you live and which languages you speak.', $ga${"objectives":["Ask 'Woher kommst du?' and answer.","Say where you live with 'in'.","Name languages with 'Ich spreche …'."],"explanation":{"en":"Use 'Ich komme aus …' for your origin and 'Ich wohne in …' for your home. Most country names need no article; a few do, such as die Türkei and die Schweiz.","ur":"اس سبق میں آپ ملک، زبان اور تعلق سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Ich komme aus + country · Ich wohne in + city","rules":[{"title":"Origin","detail_en":"'aus' is always followed by the dative, but country names usually show no ending.","detail_ur":""},{"title":"Languages","detail_en":"Languages are neuter nouns: Deutsch, Englisch, Urdu. 'Ich spreche Deutsch' needs no article.","detail_ur":""},{"title":"Country names with articles","detail_en":"die Schweiz, die Türkei, die USA, der Iran. Use 'in der Schweiz', 'in der Türkei'.","detail_ur":""}],"examples":[{"de":"Ich komme aus Pakistan.","en":"I come from Pakistan.","ur":"میں پاکستان سے ہوں۔","kind":"positive"},{"de":"Ich wohne in Berlin.","en":"I live in Berlin.","ur":"میں برلن میں رہتا ہوں۔","kind":"positive"},{"de":"Sprichst du Englisch?","en":"Do you speak English?","ur":"کیا تم انگریزی بولتے ہو؟","kind":"positive"},{"de":"Meine Freundin kommt aus der Türkei.","en":"My friend comes from Turkey.","ur":"میری دوست ترکی سے ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich bin aus Pakistan gekommen.","right":"Ich komme aus Pakistan.","why_en":"For origin, the simple present is normal; the Perfekt sounds like a one-off trip.","why_ur":"اپنے ملک کے بارے میں سادہ حال استعمال کریں۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which sentence asks about origin?","answer":"Woher kommst du?","explanation":"Woher = from where."},{"type":"fill_blank","prompt":"Ich wohne ___ Hamburg.","answer":"in","explanation":"Use 'in' with cities."},{"type":"short_answer","prompt":"Say in German: I speak Urdu.","answer":"Ich spreche Urdu.","explanation":"Use sprechen + language without an article."}],"summary_en":"Say where you come from, where you live and which languages you speak.","summary_ur":"خلاصہ: ملک، زبان اور تعلق۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A1'
  and m.module_number = 1
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 2: Basic Grammar
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a1-m2-pronouns-sein', 'Pronouns and ''sein''', 'grammar', 'Use ich, du, er, sie, es, wir, ihr, sie with the verb sein.', $ga${"objectives":["Name all personal pronouns.","Conjugate 'sein' in the present.","Introduce yourself with 'Ich bin …'."],"explanation":{"en":"The verb 'sein' (to be) is irregular and very common. Learn its forms as a block: ich bin, du bist, er/sie/es ist, wir sind, ihr seid, sie/Sie sind.","ur":"اس سبق میں آپ ضمیریں اور فعل sein سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"ich bin · du bist · er/sie/es ist · wir sind · ihr seid · sie/Sie sind","rules":[{"title":"Formal Sie","detail_en":"The formal 'Sie' always takes 'sind', even for one person: Sind Sie Frau Klein?","detail_ur":""},{"title":"sie vs sie","detail_en":"Lowercase 'sie' = she or they; capital 'Sie' = you (formal). The verb form tells you which.","detail_ur":""}],"examples":[{"de":"Ich bin Lehrerin.","en":"I am a teacher (female).","ur":"میں ٹیچر ہوں۔","kind":"positive"},{"de":"Bist du müde?","en":"Are you tired?","ur":"کیا تم تھکے ہو؟","kind":"positive"},{"de":"Wir sind aus Lahore.","en":"We are from Lahore.","ur":"ہم لاہور سے ہیں۔","kind":"positive"},{"de":"Sind Sie Herr Schmidt?","en":"Are you Mr Schmidt?","ur":"کیا آپ محترم شمٹ ہیں؟","kind":"positive"}],"common_mistakes":[{"wrong":"Ich sein Student.","right":"Ich bin Student.","why_en":"'sein' must be conjugated: ich bin.","why_ur":"فعل کو صیغے کے مطابق بدلیں: ich bin۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Du ___ sehr freundlich.","answer":"bist","explanation":"du always takes bist."},{"type":"fill_blank","prompt":"Wir ___ aus Deutschland.","answer":"sind","explanation":"wir takes sind."},{"type":"short_answer","prompt":"Make it formal: Bist du Frau Braun?","answer":"Sind Sie Frau Braun?","explanation":"Formal you = Sie + sind."}],"summary_en":"Use ich, du, er, sie, es, wir, ihr, sie with the verb sein.","summary_ur":"خلاصہ: ضمیریں اور فعل sein۔"}$ga$::jsonb, 12, 1, true),
    ('a1-m2-haben', 'The verb ''haben''', 'grammar', 'Talk about what you have: family, time, pets and everyday objects.', $ga${"objectives":["Conjugate 'haben' in the present.","Use 'ich habe' and 'du hast' in questions.","Use kein to say you do not have something."],"explanation":{"en":"The verb 'haben' (to have) is also irregular: ich habe, du hast, er/sie/es hat, wir haben, ihr habt, sie/Sie haben. Use it for possessions, family and many fixed phrases.","ur":"اس سبق میں آپ فعل haben اور ملکیت سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"ich habe · du hast · er/sie/es hat · wir haben · ihr habt · sie/Sie haben","rules":[{"title":"Time phrases","detail_en":"'Ich habe Zeit' = I have time. 'Ich habe keine Zeit' = I have no time.","detail_ur":""},{"title":"kein with nouns","detail_en":"To negate a noun, use kein/keine: Ich habe kein Auto. Ich habe keine Schwester.","detail_ur":""}],"examples":[{"de":"Ich habe einen Bruder.","en":"I have a brother.","ur":"میرا ایک بھائی ہے۔","kind":"positive"},{"de":"Hast du ein Haustier?","en":"Do you have a pet?","ur":"کیا تمہارے پاس پالتو جانور ہے؟","kind":"positive"},{"de":"Wir haben heute keine Zeit.","en":"We have no time today.","ur":"ہمارے پاس آج وقت نہیں ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe nicht ein Auto.","right":"Ich habe kein Auto.","why_en":"Negate nouns with kein, not nicht ein.","why_ur":"اسم کی نفی kein سے کریں۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Er ___ zwei Schwestern.","answer":"hat","explanation":"er/sie/es takes hat."},{"type":"fill_blank","prompt":"Ich habe ___ Zeit. (no time)","answer":"keine","explanation":"Zeit is feminine, so kein becomes keine."},{"type":"short_answer","prompt":"Translate: Do you have a pen?","answer":"Hast du einen Stift?","explanation":"Yes/no questions start with the verb."}],"summary_en":"Talk about what you have: family, time, pets and everyday objects.","summary_ur":"خلاصہ: فعل haben اور ملکیت۔"}$ga$::jsonb, 12, 2, true),
    ('a1-m2-regular-verbs', 'Regular verbs in the present', 'grammar', 'Conjugate regular verbs by removing -en and adding the right ending.', $ga${"objectives":["Find the stem of a regular verb.","Add -e, -st, -t, -en, -t, -en.","Handle stems ending in -t or -d."],"explanation":{"en":"Take a verb like 'wohnen', remove -en to get 'wohn-', then add the ending for each person. Most German verbs follow this pattern.","ur":"اس سبق میں آپ باقاعدہ فعل حال میں سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"wohn- + e · st · t · en · t · en","rules":[{"title":"Endings","detail_en":"ich wohne, du wohnst, er/sie/es wohnt, wir wohnen, ihr wohnt, sie/Sie wohnen.","detail_ur":""},{"title":"Extra e","detail_en":"If the stem ends in -t or -d, add an e before -st and -t: du arbeitest, er arbeitet.","detail_ur":""},{"title":"Vowel change","detail_en":"A few verbs change their vowel with du/er, e.g. sprechen → du sprichst, er spricht. Learn these separately.","detail_ur":""}],"examples":[{"de":"Ich wohne in Hamburg.","en":"I live in Hamburg.","ur":"میں ہیمبرگ میں رہتا ہوں۔","kind":"positive"},{"de":"Du arbeitest viel.","en":"You work a lot.","ur":"تم بہت کام کرتے ہو۔","kind":"positive"},{"de":"Sie lernt Deutsch.","en":"She learns German.","ur":"وہ جرمن سیکھتی ہے۔","kind":"positive"},{"de":"Wir spielen am Samstag Fußball.","en":"We play football on Saturday.","ur":"ہم ہفتے کو فٹبال کھیلتے ہیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Du wohnen in Berlin.","right":"Du wohnst in Berlin.","why_en":"du needs the ending -st.","why_ur":"du کے ساتھ -st لگتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Er ___ in München. (wohnen)","answer":"wohnt","explanation":"er takes -t."},{"type":"fill_blank","prompt":"Du ___ jeden Tag. (arbeiten)","answer":"arbeitest","explanation":"Stems in -t add an extra e: arbeitest."},{"type":"short_answer","prompt":"Conjugate 'lernen' for wir.","answer":"wir lernen","explanation":"wir takes the infinitive ending -en."}],"summary_en":"Conjugate regular verbs by removing -en and adding the right ending.","summary_ur":"خلاصہ: باقاعدہ فعل حال میں۔"}$ga$::jsonb, 12, 3, true),
    ('a1-m2-questions', 'Questions', 'grammar', 'Ask yes/no questions and information questions with W-words.', $ga${"objectives":["Make yes/no questions by moving the verb first.","Use wer, was, wo, wann, wie and warum.","Answer with short and full sentences."],"explanation":{"en":"In a yes/no question, the conjugated verb comes first: 'Wohnst du in Berlin?'. In a W-question, the W-word comes first and the verb second: 'Wo wohnst du?'.","ur":"اس سبق میں آپ جرمن میں سوال پوچھنا سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"W-word + verb + subject + …?","rules":[{"title":"Yes/no questions","detail_en":"Verb first: Hast du Zeit? Kommt er morgen? The answer can be Ja, Nein or Doch.","detail_ur":""},{"title":"W-words","detail_en":"wer (who), was (what), wo (where), woher (from where), wohin (to where), wann (when), wie (how), warum (why).","detail_ur":""},{"title":"Doch","detail_en":"Use 'Doch' to contradict a negative question: Hast du keine Zeit? – Doch, ich habe Zeit.","detail_ur":""}],"examples":[{"de":"Wo wohnst du?","en":"Where do you live?","ur":"تم کہاں رہتے ہو؟","kind":"positive"},{"de":"Wann beginnt der Kurs?","en":"When does the course start?","ur":"کورس کب شروع ہوتا ہے؟","kind":"positive"},{"de":"Sprichst du Deutsch?","en":"Do you speak German?","ur":"کیا تم جرمن بولتے ہو؟","kind":"positive"},{"de":"Warum lernst du German?","en":"Why are you learning German?","ur":"تم جرمن کیوں سیکھ رہے ہو؟","kind":"positive"}],"common_mistakes":[{"wrong":"Wo du wohnst?","right":"Wo wohnst du?","why_en":"In a W-question the verb stays in second position.","why_ur":"سوال میں فعل دوسری جگہ رہتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which is a correct yes/no question?","answer":"Kommst du heute?","explanation":"The verb comes first."},{"type":"fill_blank","prompt":"___ heißt du? (What is your name?)","answer":"Wie","explanation":"Use wie for 'how/what' in names."},{"type":"short_answer","prompt":"Ask: Where do you come from?","answer":"Woher kommst du?","explanation":"Woher = from where."}],"summary_en":"Ask yes/no questions and information questions with W-words.","summary_ur":"خلاصہ: جرمن میں سوال پوچھنا۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A1'
  and m.module_number = 2
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 3: Nouns and Articles
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a1-m3-gender', 'Gender and der, die, das', 'grammar', 'Learn why every German noun has a gender and how to use the definite article.', $ga${"objectives":["Name the three genders.","Use der, die and das correctly.","Recognise common gender patterns."],"explanation":{"en":"Every German noun is masculine, feminine or neuter. The article must be learned with the noun: der Tisch, die Lampe, das Fenster. There are patterns, but memorising noun + article together is the safest strategy.","ur":"اس سبق میں آپ جرمن اسم کی جنس اور der، die، das سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"der/die/das + noun","rules":[{"title":"Useful patterns","detail_en":"-er often masculine (der Lehrer), -ung/-heit/-keit usually feminine (die Zeitung), -chen/-lein neuter (das Mädchen).","detail_ur":""},{"title":"People and professions","detail_en":"Male people are usually masculine, female people feminine: der Arzt, die Ärztin.","detail_ur":""},{"title":"No perfect rule","detail_en":"Gender is grammatical, not logical: das Mädchen (girl) is neuter because of -chen.","detail_ur":""}],"examples":[{"de":"der Tisch","en":"the table","ur":"میز","kind":"positive"},{"de":"die Lampe","en":"the lamp","ur":"چراغ","kind":"positive"},{"de":"das Fenster","en":"the window","ur":"کھڑکی","kind":"positive"},{"de":"die Zeitung","en":"the newspaper","ur":"اخبار","kind":"positive"},{"de":"das Mädchen","en":"the girl","ur":"لڑکی","kind":"positive"}],"common_mistakes":[{"wrong":"die Mädchen","right":"das Mädchen","why_en":"The diminutive -chen makes the noun neuter.","why_ur":"-chen والے اسم نپنس ہوتے ہیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which article fits 'Zeitung'?","answer":"die","explanation":"-ung is normally feminine."},{"type":"fill_blank","prompt":"___ Fenster ist offen.","answer":"Das","explanation":"Fenster is neuter."},{"type":"short_answer","prompt":"What is the article for 'Lehrer'?","answer":"der","explanation":"Male professions are masculine."}],"summary_en":"Learn why every German noun has a gender and how to use the definite article.","summary_ur":"خلاصہ: جرمن اسم کی جنس اور der، die، das۔"}$ga$::jsonb, 12, 1, true),
    ('a1-m3-ein-eine', 'Indefinite articles: ein and eine', 'grammar', 'Say ''a'' or ''an'' and talk about one person or thing.', $ga${"objectives":["Use ein with masculine and neuter nouns.","Use eine with feminine nouns.","Use the negative form kein/keine."],"explanation":{"en":"The indefinite article has only two forms in the nominative: ein for masculine and neuter, eine for feminine. There is no plural form; use no article or 'keine'.","ur":"اس سبق میں آپ غیر معینہ حروف ein اور eine سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"ein + masculine/neuter · eine + feminine","rules":[{"title":"Nominative","detail_en":"der → ein, das → ein, die → eine.","detail_ur":""},{"title":"Negation","detail_en":"der/das → kein, die → keine: Das ist kein Problem. Ich habe keine Frage.","detail_ur":""},{"title":"Plural","detail_en":"Ein has no plural: Das sind Bücher. Not 'eins Bücher'.","detail_ur":""}],"examples":[{"de":"Das ist ein Stift.","en":"That is a pen.","ur":"یہ ایک قلم ہے۔","kind":"positive"},{"de":"Ich habe eine Frage.","en":"I have a question.","ur":"میرا ایک سوال ہے۔","kind":"positive"},{"de":"Das ist kein Problem.","en":"That is not a problem.","ur":"یہ کوئی مسئلہ نہیں ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe ein Schwester.","right":"Ich habe eine Schwester.","why_en":"Schwester is feminine, so use eine.","why_ur":"Schwester مونث ہے، اس لیے eine آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Das ist ___ Buch.","answer":"ein","explanation":"Buch is neuter, so ein."},{"type":"fill_blank","prompt":"Ich habe ___ Idee.","answer":"eine","explanation":"Idee is feminine."},{"type":"short_answer","prompt":"Make it negative: Das ist ein Problem.","answer":"Das ist kein Problem.","explanation":"Neuter noun → kein."}],"summary_en":"Say 'a' or 'an' and talk about one person or thing.","summary_ur":"خلاصہ: غیر معینہ حروف ein اور eine۔"}$ga$::jsonb, 12, 2, true),
    ('a1-m3-plurals', 'Plural forms', 'grammar', 'Form and recognise the most common German plural patterns.', $ga${"objectives":["Recognise common plural endings.","Use the plural definite article 'die'.","Match adjectives and verbs with plural nouns."],"explanation":{"en":"All plural nouns use 'die' in the nominative. The noun itself changes in different ways: -e, -er, -n/-en, -s, or no ending with an umlaut.","ur":"اس سبق میں آپ جرمن اسم کی جمع سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"die + plural noun","rules":[{"title":"Common endings","detail_en":"der Tisch → die Tische, das Kind → die Kinder, die Frau → die Frauen, das Auto → die Autos.","detail_ur":""},{"title":"Umlaut plurals","detail_en":"Some add an umlaut and -e or -er: der Stuhl → die Stühle, das Haus → die Häuser.","detail_ur":""},{"title":"No plural","detail_en":"Some nouns have no plural: die Milch, das Wasser, die Zeit.","detail_ur":""}],"examples":[{"de":"die Kinder","en":"the children","ur":"بچے","kind":"positive"},{"de":"die Frauen","en":"the women","ur":"عورتیں","kind":"positive"},{"de":"die Autos","en":"the cars","ur":"کاریں","kind":"positive"},{"de":"die Stühle","en":"the chairs","ur":"کرسیاں","kind":"positive"}],"common_mistakes":[{"wrong":"die Kinders","right":"die Kinder","why_en":"Kind takes -er in the plural, not -s.","why_ur":"Kind کی جمع Kinder ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"What is the plural of 'das Haus'?","answer":"die Häuser","explanation":"Haus takes an umlaut and -er."},{"type":"fill_blank","prompt":"Die ___ (woman) sprechen Deutsch.","answer":"Frauen","explanation":"Frau → Frauen."},{"type":"short_answer","prompt":"What is the plural article for all nouns?","answer":"die","explanation":"All nominative plurals use die."}],"summary_en":"Form and recognise the most common German plural patterns.","summary_ur":"خلاصہ: جرمن اسم کی جمع۔"}$ga$::jsonb, 12, 3, true),
    ('a1-m3-possessives', 'Possessives and kein', 'grammar', 'Say my, your, his and her, and negate nouns correctly.', $ga${"objectives":["Use mein/meine and dein/deine.","Match possessives to the noun's gender.","Use kein/keine to negate nouns."],"explanation":{"en":"Possessive words take the same endings as ein/eine: mein Bruder, meine Schwester, mein Kind. The ending depends on the noun that follows, not on the owner.","ur":"اس سبق میں آپ ملکیت کے الفاظ اور kein سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"mein/dein/sein/ihr + noun","rules":[{"title":"Forms","detail_en":"ich → mein, du → dein, er → sein, sie → ihr, wir → unser, ihr → euer, sie/Sie → ihr/Ihr.","detail_ur":""},{"title":"Endings","detail_en":"Masculine/neuter: -; feminine/plural: -e. mein Vater, meine Mutter, meine Eltern.","detail_ur":""},{"title":"kein","detail_en":"kein follows the same pattern: kein Bruder, keine Schwester, keine Kinder.","detail_ur":""}],"examples":[{"de":"Mein Vater heißt Ali.","en":"My father is called Ali.","ur":"میرے والد کا نام علی ہے۔","kind":"positive"},{"de":"Meine Mutter kommt aus Lahore.","en":"My mother comes from Lahore.","ur":"میری والدہ لاہور سے ہیں۔","kind":"positive"},{"de":"Ist das dein Handy?","en":"Is that your phone?","ur":"کیا یہ تمہارا فون ہے؟","kind":"positive"},{"de":"Ich habe keine Geschwister.","en":"I have no siblings.","ur":"میرے کوئی بہن بھائی نہیں ہیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Mein Schwester ist Ärztin.","right":"Meine Schwester ist Ärztin.","why_en":"Schwester is feminine, so mein becomes meine.","why_ur":"مونث اسم کے ساتھ meine آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: ___ Mutter ist Lehrerin.","answer":"Meine","explanation":"Mutter is feminine."},{"type":"fill_blank","prompt":"Ist das ___ Buch? (your, neuter)","answer":"dein","explanation":"Neuter noun takes dein without an ending."},{"type":"short_answer","prompt":"Translate: I have no car.","answer":"Ich habe kein Auto.","explanation":"Auto is neuter → kein."}],"summary_en":"Say my, your, his and her, and negate nouns correctly.","summary_ur":"خلاصہ: ملکیت کے الفاظ اور kein۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A1'
  and m.module_number = 3
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 4: Sentence Formation
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a1-m4-word-order', 'Word order: the verb comes second', 'grammar', 'Build correct main clauses with the conjugated verb in position two.', $ga${"objectives":["Put the conjugated verb in second position.","Move the subject after a fronted time or place phrase.","Use the order time – manner – place."],"explanation":{"en":"In a German main clause, the conjugated verb is always the second element. If you start with a time phrase, the subject moves behind the verb: 'Am Montag arbeite ich.'","ur":"اس سبق میں آپ جرمن جملے کی ترتیب سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Position 1 + verb + subject + rest","rules":[{"title":"Verb second","detail_en":"Ich lerne heute Deutsch. / Heute lerne ich Deutsch. The verb stays second.","detail_ur":""},{"title":"Time before place","detail_en":"Ich fahre morgen mit dem Bus nach Berlin. (time – manner – place)","detail_ur":""},{"title":"Statement vs question","detail_en":"In yes/no questions the verb moves to position one.","detail_ur":""}],"examples":[{"de":"Ich lerne heute Deutsch.","en":"I am learning German today.","ur":"میں آج جرمن سیکھ رہا ہوں۔","kind":"positive"},{"de":"Heute lerne ich Deutsch.","en":"Today I am learning German.","ur":"آج میں جرمن سیکھ رہا ہوں۔","kind":"positive"},{"de":"Am Samstag fahren wir nach Köln.","en":"On Saturday we are going to Cologne.","ur":"ہفتے کو ہم کولون جا رہے ہیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Heute ich lerne Deutsch.","right":"Heute lerne ich Deutsch.","why_en":"After a fronted phrase, the verb still comes second and the subject follows it.","why_ur":"پہلے وقت لکھیں تو فعل دوسری جگہ اور فاعل اس کے بعد آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which sentence is correct?","answer":"Morgen arbeite ich.","explanation":"Verb second after the time phrase."},{"type":"fill_blank","prompt":"Am Abend ___ ich Musik. (hören)","answer":"höre","explanation":"Verb in second position."},{"type":"short_answer","prompt":"Rewrite with 'Heute' first: Ich gehe ins Kino.","answer":"Heute gehe ich ins Kino.","explanation":"Subject moves behind the verb."}],"summary_en":"Build correct main clauses with the conjugated verb in position two.","summary_ur":"خلاصہ: جرمن جملے کی ترتیب۔"}$ga$::jsonb, 12, 1, true),
    ('a1-m4-negation', 'Negation with nicht and kein', 'grammar', 'Say no to verbs, adjectives and nouns with the right negative word.', $ga${"objectives":["Use 'nicht' for verbs and adjectives.","Use 'kein' for nouns.","Place 'nicht' in the right position."],"explanation":{"en":"Use 'nicht' to negate an action, an adjective or a whole sentence. Use 'kein' before a noun that has ein or no article. 'Nicht' usually stands at the end of the sentence or before the word it negates.","ur":"اس سبق میں آپ نفی: nicht اور kein سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"nicht + verb/adjective · kein + noun","rules":[{"title":"kein","detail_en":"Ich habe kein Geld. Er ist kein Lehrer. Wir haben keine Zeit.","detail_ur":""},{"title":"nicht position","detail_en":"Ich komme heute nicht. Das ist nicht gut. Er wohnt nicht in Berlin.","detail_ur":""},{"title":"nicht vs kein","detail_en":"If the positive sentence uses ein or no article, negate with kein. If it uses der/die/das, use nicht: Das ist nicht der Bus.","detail_ur":""}],"examples":[{"de":"Ich arbeite heute nicht.","en":"I am not working today.","ur":"میں آج کام نہیں کر رہا۔","kind":"positive"},{"de":"Das ist nicht teuer.","en":"That is not expensive.","ur":"یہ مہنگا نہیں ہے۔","kind":"positive"},{"de":"Ich habe keine Zeit.","en":"I have no time.","ur":"میرے پاس وقت نہیں ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe nicht Zeit.","right":"Ich habe keine Zeit.","why_en":"Zeit is a noun, so use keine.","why_ur":"اسم کی نفی kein/keine سے ہوتی ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Das ist ___ Problem.","answer":"kein","explanation":"Problem is neuter."},{"type":"fill_blank","prompt":"Ich verstehe das ___.","answer":"nicht","explanation":"Negate the verb with nicht at the end."},{"type":"short_answer","prompt":"Negate: Ich habe ein Auto.","answer":"Ich habe kein Auto.","explanation":"Noun with ein → kein."}],"summary_en":"Say no to verbs, adjectives and nouns with the right negative word.","summary_ur":"خلاصہ: نفی: nicht اور kein۔"}$ga$::jsonb, 12, 2, true),
    ('a1-m4-accusative', 'The accusative case', 'grammar', 'Use the accusative for the direct object and change only the masculine article.', $ga${"objectives":["Identify the direct object.","Change der → den and ein → einen.","Use mich, dich, ihn, sie, es."],"explanation":{"en":"The accusative marks the person or thing that receives the action. Only masculine articles change: der → den, ein → einen. Feminine, neuter and plural stay the same.","ur":"اس سبق میں آپ مفعولِ بہ (accusative) کا استعمال سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"subject + verb + accusative object","rules":[{"title":"Articles","detail_en":"der Stift → den Stift, ein Stift → einen Stift. die Lampe → die Lampe, das Buch → das Buch.","detail_ur":""},{"title":"Pronouns","detail_en":"ich → mich, du → dich, er → ihn, sie → sie, es → es, wir → uns, ihr → euch, sie/Sie → sie/Sie.","detail_ur":""},{"title":"Common verbs","detail_en":"haben, kaufen, essen, trinken, sehen, brauchen and möchten often take an accusative object.","detail_ur":""}],"examples":[{"de":"Ich kaufe den Apfel.","en":"I am buying the apple.","ur":"میں سیب خرید رہا ہوں۔","kind":"positive"},{"de":"Ich habe einen Bruder.","en":"I have a brother.","ur":"میرا ایک بھائی ہے۔","kind":"positive"},{"de":"Siehst du mich?","en":"Do you see me?","ur":"کیا تم مجھے دیکھ رہے ہو؟","kind":"positive"}],"common_mistakes":[{"wrong":"Ich kaufe der Apfel.","right":"Ich kaufe den Apfel.","why_en":"Apfel is masculine, so der becomes den in the accusative.","why_ur":"مذکر اسم کے ساتھ der کا den بنتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Ich brauche ___ Stift. (ein)","answer":"einen","explanation":"Masculine accusative → einen."},{"type":"fill_blank","prompt":"Ich sehe ___ Frau. (die)","answer":"die","explanation":"Feminine accusative does not change."},{"type":"short_answer","prompt":"Replace 'den Mann' with a pronoun: Ich sehe den Mann.","answer":"Ich sehe ihn.","explanation":"Masculine accusative pronoun = ihn."}],"summary_en":"Use the accusative for the direct object and change only the masculine article.","summary_ur":"خلاصہ: مفعولِ بہ (accusative) کا استعمال۔"}$ga$::jsonb, 12, 3, true),
    ('a1-m4-modals', 'Modal verbs and separable verbs', 'grammar', 'Express ability, permission and obligation, and use verbs like aufstehen.', $ga${"objectives":["Conjugate können, müssen, wollen and möchten.","Place the second verb at the end.","Split separable verbs like aufstehen."],"explanation":{"en":"Modal verbs change the main verb into an infinitive at the end: 'Ich kann heute nicht kommen.' Separable verbs split: 'Ich stehe um sieben Uhr auf.'","ur":"اس سبق میں آپ موڈل فعل اور الگ ہونے والے فعل سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"modal verb + … + infinitive","rules":[{"title":"Modal forms","detail_en":"können: kann, kannst, kann, können, könnt, können. müssen: muss, musst, muss, müssen, müsst, müssen.","detail_ur":""},{"title":"Sentence bracket","detail_en":"The modal is in position two, the infinitive at the end: Wir wollen am Wochenende nach Berlin fahren.","detail_ur":""},{"title":"Separable verbs","detail_en":"aufstehen → ich stehe auf, einkaufen → ich kaufe ein, anrufen → ich rufe an.","detail_ur":""}],"examples":[{"de":"Ich kann gut kochen.","en":"I can cook well.","ur":"میں اچھا کھانا پکا سکتا ہوں۔","kind":"positive"},{"de":"Wir müssen jetzt gehen.","en":"We have to go now.","ur":"ہمیں ابھی جانا ہے۔","kind":"positive"},{"de":"Ich stehe um sechs Uhr auf.","en":"I get up at six o'clock.","ur":"میں چھ بجے اٹھتا ہوں۔","kind":"positive"},{"de":"Rufst du mich später an?","en":"Will you call me later?","ur":"کیا تم مجھے بعد میں کال کروگے؟","kind":"positive"}],"common_mistakes":[{"wrong":"Ich kann kommen heute nicht.","right":"Ich kann heute nicht kommen.","why_en":"The infinitive goes to the end.","why_ur":"دوسرا فعل جملے کے آخر میں آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Ich ___ heute nicht arbeiten. (können)","answer":"kann","explanation":"ich kann."},{"type":"fill_blank","prompt":"Ich stehe um sieben Uhr ___. (aufstehen)","answer":"auf","explanation":"Separable prefix goes to the end."},{"type":"short_answer","prompt":"Translate: We want to travel to Berlin.","answer":"Wir wollen nach Berlin fahren.","explanation":"Modal + infinitive at the end."}],"summary_en":"Express ability, permission and obligation, and use verbs like aufstehen.","summary_ur":"خلاصہ: موڈل فعل اور الگ ہونے والے فعل۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A1'
  and m.module_number = 4
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 5: Everyday German
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a1-m5-family', 'Family and people', 'vocabulary', 'Talk about your family, ages and relationships.', $ga${"objectives":["Name close family members.","Say how old someone is.","Use 'mein/meine' with family words."],"explanation":{"en":"Family words are some of the first nouns you need. Learn each word with its article: der Vater, die Mutter, die Eltern (plural).","ur":"اس سبق میں آپ خاندان اور لوگ سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"mein/meine + family noun","rules":[{"title":"Close family","detail_en":"der Vater, die Mutter, der Sohn, die Tochter, der Bruder, die Schwester, die Eltern, die Geschwister.","detail_ur":""},{"title":"Extended family","detail_en":"der Großvater, die Großmutter, der Onkel, die Tante, der Cousin, die Cousine.","detail_ur":""},{"title":"Age","detail_en":"Ich bin 25 Jahre alt. Mein Bruder ist zehn. Use 'Jahre alt' after a number.","detail_ur":""}],"examples":[{"de":"Meine Familie ist klein.","en":"My family is small.","ur":"میرا خاندان چھوٹا ہے۔","kind":"positive"},{"de":"Ich habe zwei Schwestern.","en":"I have two sisters.","ur":"میری دو بہنیں ہیں۔","kind":"positive"},{"de":"Mein Vater ist 55 Jahre alt.","en":"My father is 55 years old.","ur":"میرے والد 55 سال کے ہیں۔","kind":"positive"},{"de":"Meine Großmutter wohnt bei uns.","en":"My grandmother lives with us.","ur":"میری دادی ہمارے ساتھ رہتی ہیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich bin 25 Jahre.","right":"Ich bin 25 Jahre alt.","why_en":"Add 'alt' when giving an age.","why_ur":"عمر بتاتے وقت 'alt' لگائیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which word means 'parents'?","answer":"die Eltern","explanation":"Eltern is plural: parents."},{"type":"fill_blank","prompt":"Meine ___ heißt Fatima. (mother)","answer":"Mutter","explanation":"die Mutter = mother."},{"type":"short_answer","prompt":"Say: I have one brother.","answer":"Ich habe einen Bruder.","explanation":"Bruder is masculine accusative → einen."}],"summary_en":"Talk about your family, ages and relationships.","summary_ur":"خلاصہ: خاندان اور لوگ۔"}$ga$::jsonb, 12, 1, true),
    ('a1-m5-food', 'Food and drink', 'vocabulary', 'Order and talk about everyday food, drinks and meals.', $ga${"objectives":["Name common foods and drinks.","Use 'ich esse' and 'ich trinke'.","Say what you like and dislike."],"explanation":{"en":"Food vocabulary is best learned in pairs: das Brot, der Käse, das Wasser. Use 'Ich esse gern …' for things you like eating and 'Ich trinke gern …' for drinks.","ur":"اس سبق میں آپ کھانا، پینا اور کھانے کے اوقات سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Ich esse/trinke gern + noun","rules":[{"title":"Meals","detail_en":"das Frühstück, das Mittagessen, das Abendessen. 'Zum Frühstück esse ich …' = For breakfast I eat …","detail_ur":""},{"title":"Likes","detail_en":"gern = gladly. Ich mag … = I like … Use 'nicht gern' for dislike.","detail_ur":""},{"title":"Container words","detail_en":"ein Glas Wasser, eine Tasse Kaffee, eine Flasche Milch.","detail_ur":""}],"examples":[{"de":"Ich trinke gern Tee.","en":"I like drinking tea.","ur":"مجھے چائے پینا پسند ہے۔","kind":"positive"},{"de":"Zum Frühstück esse ich Brot mit Käse.","en":"For breakfast I eat bread with cheese.","ur":"ناشتے میں میں پنیر کے ساتھ روٹی کھاتا ہوں۔","kind":"positive"},{"de":"Ich mag keinen Kaffee.","en":"I do not like coffee.","ur":"مجھے کافی پسند نہیں۔","kind":"positive"},{"de":"Die Rechnung, bitte.","en":"The bill, please.","ur":"بل دیجیے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich esse gern Wasser.","right":"Ich trinke gern Wasser.","why_en":"Use trinken for drinks, essen for food.","why_ur":"پانی کے لیے trinken استعمال کریں۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which sentence is correct?","answer":"Ich trinke gern Milch.","explanation":"Milk is drunk, not eaten."},{"type":"fill_blank","prompt":"Zum ___ esse ich ein Ei. (breakfast)","answer":"Frühstück","explanation":"das Frühstück = breakfast."},{"type":"short_answer","prompt":"Say: I would like a coffee, please.","answer":"Ich möchte einen Kaffee, bitte.","explanation":"möchten + accusative."}],"summary_en":"Order and talk about everyday food, drinks and meals.","summary_ur":"خلاصہ: کھانا، پینا اور کھانے کے اوقات۔"}$ga$::jsonb, 12, 2, true),
    ('a1-m5-shopping', 'Shopping and prices', 'communication', 'Ask for products, quantities and prices in a shop.', $ga${"objectives":["Ask where a product is.","Say how much you want.","Understand and ask about the price."],"explanation":{"en":"In a German shop, start with 'Entschuldigung' and ask a short question. Quantities use units such as ein Kilo, ein Liter, eine Flasche and ein Stück.","ur":"اس سبق میں آپ خریداری اور قیمتیں سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Ich möchte + quantity + product","rules":[{"title":"Quantities","detail_en":"ein Kilo Tomaten, 500 Gramm Käse, ein Liter Milch, eine Flasche Wasser, ein Stück Kuchen.","detail_ur":""},{"title":"Prices","detail_en":"Was kostet das? Wie viel kostet das? Das kostet 2,50 Euro.","detail_ur":""},{"title":"Politeness","detail_en":"Use 'Ich möchte …' and 'bitte'. 'Ich will' can sound blunt.","detail_ur":""}],"examples":[{"de":"Entschuldigung, wo ist das Brot?","en":"Excuse me, where is the bread?","ur":"معاف کیجیے، روٹی کہاں ہے؟","kind":"positive"},{"de":"Ich möchte ein Kilo Äpfel, bitte.","en":"I would like a kilo of apples, please.","ur":"مجھے ایک کلو سیب چاہیے، براہِ کرم۔","kind":"positive"},{"de":"Was kostet die Milch?","en":"How much does the milk cost?","ur":"دودھ کی قیمت کتنی ہے؟","kind":"positive"},{"de":"Kann ich mit Karte bezahlen?","en":"Can I pay by card?","ur":"کیا میں کارڈ سے ادائیگی کر سکتا ہوں؟","kind":"positive"}],"common_mistakes":[{"wrong":"Ich will ein Kilo Äpfel.","right":"Ich möchte ein Kilo Äpfel, bitte.","why_en":"möchten + bitte is much more polite in a shop.","why_ur":"دکان میں möchten اور bitte زیادہ شائستہ ہیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"How do you ask the price?","answer":"Was kostet das?","explanation":"Was kostet = how much does it cost."},{"type":"fill_blank","prompt":"Ich möchte ___ Flasche Wasser. (a)","answer":"eine","explanation":"Flasche is feminine."},{"type":"short_answer","prompt":"Say: I would like 500 grams of cheese.","answer":"Ich möchte 500 Gramm Käse.","explanation":"Use the quantity before the product."}],"summary_en":"Ask for products, quantities and prices in a shop.","summary_ur":"خلاصہ: خریداری اور قیمتیں۔"}$ga$::jsonb, 12, 3, true),
    ('a1-m5-routine', 'Time, routine and weather', 'communication', 'Tell the time, describe your day and talk about the weather.', $ga${"objectives":["Ask and tell the time.","Describe a weekday with time expressions.","Talk about the weather with 'es ist'."],"explanation":{"en":"Use 'Um wie viel Uhr …?' to ask the time of an action. The weather is impersonal: 'Es ist kalt', 'Es regnet', 'Die Sonne scheint'.","ur":"اس سبق میں آپ وقت، روزمرہ اور موسم سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Um + time + verb + …","rules":[{"title":"Clock time","detail_en":"Es ist sieben Uhr. Es ist halb acht = 7:30 (half TO eight). Es ist Viertel nach sieben = 7:15.","detail_ur":""},{"title":"Daily routine","detail_en":"Ich stehe auf, frühstücke, fahre zur Arbeit, arbeite, komme nach Hause, koche und schlafe.","detail_ur":""},{"title":"Weather","detail_en":"Es ist sonnig, bewölkt, windig, kalt, warm. Es regnet. Es schneit.","detail_ur":""}],"examples":[{"de":"Es ist halb acht.","en":"It is 7:30.","ur":"ساڑھے سات بجے ہیں۔","kind":"positive"},{"de":"Ich stehe um sechs Uhr auf.","en":"I get up at six o'clock.","ur":"میں چھ بجے اٹھتا ہوں۔","kind":"positive"},{"de":"Am Nachmittag regnet es oft.","en":"In the afternoon it often rains.","ur":"دوپہر کے بعد اکثر بارش ہوتی ہے۔","kind":"positive"},{"de":"Heute ist es sehr warm.","en":"Today it is very warm.","ur":"آج بہت گرمی ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Es ist halb sieben means 6:30.","right":"Es ist halb sieben = 6:30.","why_en":"German 'halb' points to the next hour: half way TO seven.","why_ur":"جرمن میں 'halb sieben' کا مطلب ساڑھے چھ ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"What time is 'halb neun'?","answer":"8:30","explanation":"halb + next hour = half way to nine."},{"type":"fill_blank","prompt":"Es ___ heute. (rain)","answer":"regnet","explanation":"Weather verb: es regnet."},{"type":"short_answer","prompt":"Say: I get up at 6:30.","answer":"Ich stehe um halb sieben auf.","explanation":"halb sieben = 6:30."}],"summary_en":"Tell the time, describe your day and talk about the weather.","summary_ur":"خلاصہ: وقت، روزمرہ اور موسم۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A1'
  and m.module_number = 5
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 6: Basic Communication
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a1-m6-introductions', 'Introductions and small talk', 'communication', 'Introduce yourself, ask simple questions and keep a short conversation going.', $ga${"objectives":["Give your name, origin and job.","Ask three follow-up questions.","End a conversation politely."],"explanation":{"en":"A good introduction has three parts: your name, where you are from and what you do. Then ask the same question back to keep the conversation going.","ur":"اس سبق میں آپ تعارف اور مختصر گفتگو سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Ich heiße … · Ich komme aus … · Ich arbeite als …","rules":[{"title":"Questions back","detail_en":"Und du? / Und Sie? is a natural way to return a question.","detail_ur":""},{"title":"Jobs","detail_en":"Ich bin Lehrer / Lehrerin. Ich arbeite als Ingenieur / Ingenieurin.","detail_ur":""},{"title":"Polite endings","detail_en":"Es war schön, Sie kennenzulernen. Bis bald!","detail_ur":""}],"examples":[{"de":"Hallo, ich heiße Nadia.","en":"Hello, my name is Nadia.","ur":"ہیلو، میرا نام نادیہ ہے۔","kind":"positive"},{"de":"Ich komme aus Spanien und wohne jetzt in Bonn.","en":"I am from Spain and now live in Bonn.","ur":"میں سپین سے ہوں اور اب بون میں رہتی ہوں۔","kind":"positive"},{"de":"Was machst du beruflich?","en":"What do you do for a living?","ur":"تم پیشے کے لحاظ سے کیا کرتے ہو؟","kind":"positive"},{"de":"Und du? Woher kommst du?","en":"And you? Where are you from?","ur":"اور تم؟ کہاں سے ہو؟","kind":"positive"}],"common_mistakes":[{"wrong":"Ich bin heiße Ali.","right":"Ich heiße Ali.","why_en":"Use either 'Ich bin Ali' or 'Ich heiße Ali', not both.","why_ur":"یا 'Ich bin' یا 'Ich heiße' استعمال کریں۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which question asks about a job?","answer":"Was machst du beruflich?","explanation":"beruflich = professionally."},{"type":"fill_blank","prompt":"Ich komme ___ Pakistan.","answer":"aus","explanation":"kommen aus = come from."},{"type":"short_answer","prompt":"Introduce yourself in one sentence.","answer":"Ich heiße … und komme aus …","explanation":"Name + origin."}],"summary_en":"Introduce yourself, ask simple questions and keep a short conversation going.","summary_ur":"خلاصہ: تعارف اور مختصر گفتگو۔"}$ga$::jsonb, 12, 1, true),
    ('a1-m6-directions', 'Asking for directions', 'communication', 'Ask where a place is and understand simple directions.', $ga${"objectives":["Ask politely for a place.","Understand left, right, straight ahead and 'bei'.","Repeat directions to confirm."],"explanation":{"en":"Start with 'Entschuldigung' and ask 'Wo ist …?'. Directions use imperatives such as 'Gehen Sie geradeaus', 'Biegen Sie links ab'.","ur":"اس سبق میں آپ راستہ پوچھنا اور سمجھنا سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Entschuldigung, wo ist …?","rules":[{"title":"Place words","detail_en":"der Bahnhof, die Apotheke, der Supermarkt, die Toilette, das Hotel, die Haltestelle.","detail_ur":""},{"title":"Directions","detail_en":"links, rechts, geradeaus, die erste Straße links, neben, gegenüber, an der Ecke.","detail_ur":""},{"title":"Confirm","detail_en":"Also, die erste Straße rechts? – Ja, genau.","detail_ur":""}],"examples":[{"de":"Entschuldigung, wo ist der Bahnhof?","en":"Excuse me, where is the train station?","ur":"معاف کیجیے، ریلوے اسٹیشن کہاں ہے؟","kind":"positive"},{"de":"Gehen Sie geradeaus und dann links.","en":"Go straight ahead and then left.","ur":"سیدھے جائیں اور پھر بائیں مڑیں۔","kind":"positive"},{"de":"Die Apotheke ist neben dem Supermarkt.","en":"The pharmacy is next to the supermarket.","ur":"فارمیسی سپر مارکیٹ کے ساتھ ہے۔","kind":"positive"},{"de":"Ist es weit von hier?","en":"Is it far from here?","ur":"کیا یہ یہاں سے دور ہے؟","kind":"positive"}],"common_mistakes":[{"wrong":"Wo ist der Toilette?","right":"Wo ist die Toilette?","why_en":"Toilette is feminine, so use die.","why_ur":"Toilette مونث ہے، اس لیے die آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"What does 'geradeaus' mean?","answer":"straight ahead","explanation":"geradeaus = straight ahead."},{"type":"fill_blank","prompt":"Die Apotheke ist ___ dem Bahnhof. (next to)","answer":"neben","explanation":"neben + dative."},{"type":"short_answer","prompt":"Ask politely where the toilet is.","answer":"Entschuldigung, wo ist die Toilette?","explanation":"Entschuldigung makes it polite."}],"summary_en":"Ask where a place is and understand simple directions.","summary_ur":"خلاصہ: راستہ پوچھنا اور سمجھنا۔"}$ga$::jsonb, 12, 2, true),
    ('a1-m6-restaurant', 'In a restaurant', 'communication', 'Order a meal, ask for the bill and handle simple requests.', $ga${"objectives":["Ask for a table and a menu.","Order food and drinks politely.","Ask for the bill and pay."],"explanation":{"en":"In a restaurant, use 'Ich möchte …' or 'Ich nehme …'. The bill is 'die Rechnung'. 'Zusammen oder getrennt?' asks whether you pay together or separately.","ur":"اس سبق میں آپ ریستوران میں آرڈر اور بل سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Ich möchte/nehme + accusative · Die Rechnung, bitte.","rules":[{"title":"Opening","detail_en":"Einen Tisch für zwei, bitte. Die Speisekarte, bitte.","detail_ur":""},{"title":"Ordering","detail_en":"Ich nehme die Suppe und ein Wasser. Was empfehlen Sie?","detail_ur":""},{"title":"Paying","detail_en":"Die Rechnung, bitte. Zusammen, bitte. Kann ich mit Karte bezahlen?","detail_ur":""}],"examples":[{"de":"Einen Tisch für zwei, bitte.","en":"A table for two, please.","ur":"دو کے لیے میز، براہِ کرم۔","kind":"positive"},{"de":"Ich nehme die Suppe.","en":"I will have the soup.","ur":"میں سوپ لوں گا۔","kind":"positive"},{"de":"Die Rechnung, bitte.","en":"The bill, please.","ur":"بل دیجیے۔","kind":"positive"},{"de":"Das war sehr lecker.","en":"That was very tasty.","ur":"یہ بہت مزیدار تھا۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich möchte der Suppe.","right":"Ich möchte die Suppe.","why_en":"The direct object is accusative; feminine stays die.","why_ur":"مفعول کے ساتھ مونث 'die' ہی رہتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"How do you ask for the bill?","answer":"Die Rechnung, bitte.","explanation":"Rechnung = bill."},{"type":"fill_blank","prompt":"Ich möchte ___ Wasser, bitte. (a)","answer":"ein","explanation":"Wasser is neuter."},{"type":"short_answer","prompt":"Say: The food was very good.","answer":"Das Essen war sehr gut.","explanation":"Use war (Präteritum of sein)."}],"summary_en":"Order a meal, ask for the bill and handle simple requests.","summary_ur":"خلاصہ: ریستوران میں آرڈر اور بل۔"}$ga$::jsonb, 12, 3, true),
    ('a1-m6-appointments', 'Appointments and invitations', 'communication', 'Make, accept and decline simple appointments.', $ga${"objectives":["Suggest a day and time.","Accept or decline politely.","Ask someone to repeat or confirm."],"explanation":{"en":"Use 'Hast du am … Zeit?' for friends and 'Haben Sie am … Zeit?' for formal situations. Decline with a reason: 'Leider habe ich keine Zeit, weil …'.","ur":"اس سبق میں آپ ملاقات طے کرنا اور دعوت دینا سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Hast du am + day + Zeit?","rules":[{"title":"Days","detail_en":"am Montag, am Dienstag, am Mittwoch, am Donnerstag, am Freitag, am Samstag, am Sonntag.","detail_ur":""},{"title":"Accepting","detail_en":"Ja, gern. Das passt gut. Um wie viel Uhr?","detail_ur":""},{"title":"Declining","detail_en":"Leider nicht. Ich habe schon einen Termin. Wie wäre es am Freitag?","detail_ur":""}],"examples":[{"de":"Hast du am Freitag Zeit?","en":"Do you have time on Friday?","ur":"کیا تمہارے پاس جمعے کو وقت ہے؟","kind":"positive"},{"de":"Ja, gern. Um wie viel Uhr?","en":"Yes, gladly. At what time?","ur":"ہاں، خوشی سے۔ کتنے بجے؟","kind":"positive"},{"de":"Leider habe ich keine Zeit.","en":"Unfortunately I have no time.","ur":"بدقسمتی سے میرے پاس وقت نہیں۔","kind":"positive"},{"de":"Passt es dir um sieben?","en":"Does seven work for you?","ur":"کیا سات بجے تمہارے لیے ٹھیک ہے؟","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe Zeit am Freitag?","right":"Hast du am Freitag Zeit?","why_en":"For a question, the verb comes first.","why_ur":"سوال میں فعل پہلے آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"How do you accept an invitation?","answer":"Ja, gern.","explanation":"gern expresses willingness."},{"type":"fill_blank","prompt":"Hast du ___ Samstag Zeit?","answer":"am","explanation":"Days use am."},{"type":"short_answer","prompt":"Decline politely: I have no time on Monday.","answer":"Leider habe ich am Montag keine Zeit.","explanation":"Leider softens the refusal."}],"summary_en":"Make, accept and decline simple appointments.","summary_ur":"خلاصہ: ملاقات طے کرنا اور دعوت دینا۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A1'
  and m.module_number = 6
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 7: A1 Practice
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a1-m7-reading-listening', 'Reading and listening strategies', 'practice', 'Use simple strategies to understand short A1 texts and audio.', $ga${"objectives":["Find key words in a short text.","Predict content from the title.","Listen for numbers, names and times."],"explanation":{"en":"You do not need every word. Look for known words, numbers and names. In listening, focus on the question first, then listen for the answer.","ur":"اس سبق میں آپ پڑھنے اور سننے کی حکمتِ عملی سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Question → key words → answer","rules":[{"title":"Skimming","detail_en":"Read the title and the first sentence. Ask: who, where, when, what?","detail_ur":""},{"title":"Scanning","detail_en":"For a price or time, look only for numbers and currency words.","detail_ur":""},{"title":"Listening twice","detail_en":"First listen for the situation, then for the specific detail.","detail_ur":""}],"examples":[{"de":"Die Apotheke ist am Marktplatz.","en":"The pharmacy is on the market square.","ur":"فارمیسی بازار کے چوک پر ہے۔","kind":"positive"},{"de":"Der Zug fährt um 14:30 Uhr.","en":"The train leaves at 14:30.","ur":"ٹرین 14:30 بجے روانہ ہوتی ہے۔","kind":"positive"},{"de":"Öffnungszeiten: Montag bis Freitag, 9 bis 18 Uhr.","en":"Opening hours: Monday to Friday, 9 to 18.","ur":"اوقاتِ کار: پیر تا جمعہ، 9 سے 18 بجے۔","kind":"positive"}],"common_mistakes":[{"wrong":"I must understand every word.","right":"Focus on the key words and the question.","why_en":"For A1, key-word reading is enough; do not panic about unknown words.","why_ur":"ہر لفظ سمجھنا ضروری نہیں؛ اہم الفاظ پر توجہ دیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"A text says 'Die Praxis ist geschlossen'. What does it mean?","answer":"The practice is closed.","explanation":"geschlossen = closed."},{"type":"fill_blank","prompt":"A ticket says 'Abfahrt 09:15'. What time does it leave?","answer":"09:15","explanation":"Abfahrt = departure."},{"type":"short_answer","prompt":"Name one strategy for listening.","answer":"Listen for key words / numbers.","explanation":"Key words carry the answer."}],"summary_en":"Use simple strategies to understand short A1 texts and audio.","summary_ur":"خلاصہ: پڑھنے اور سننے کی حکمتِ عملی۔"}$ga$::jsonb, 12, 1, true),
    ('a1-m7-writing', 'Writing a short message', 'practice', 'Write a greeting, an invitation or a short message of 4-6 sentences.', $ga${"objectives":["Use a greeting and a closing.","Write short, correct main clauses.","Check articles, verb endings and capitals."],"explanation":{"en":"A1 writing is about clear, short sentences. Plan three points: why you are writing, the key information and a closing. Then check every verb and noun.","ur":"اس سبق میں آپ مختصر جرمن پیغام لکھنا سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Greeting + information + closing","rules":[{"title":"Greetings","detail_en":"Liebe Anna, / Hallo Ben, / Guten Tag Frau Weber,","detail_ur":""},{"title":"Closings","detail_en":"Viele Grüße / Bis bald / Mit freundlichen Grüßen (formal)","detail_ur":""},{"title":"Capital letters","detail_en":"All nouns are capitalised in German: Haus, Zeit, Freund.","detail_ur":""}],"examples":[{"de":"Hallo Ben, hast du am Samstag Zeit?","en":"Hi Ben, do you have time on Saturday?","ur":"ہیلو بین، کیا تمہارے پاس ہفتے کو وقت ہے؟","kind":"positive"},{"de":"Wir können um 18 Uhr ins Kino gehen.","en":"We can go to the cinema at 18:00.","ur":"ہم 18 بجے سنیما جا سکتے ہیں۔","kind":"positive"},{"de":"Viele Grüße, Sara","en":"Best wishes, Sara","ur":"بہت دعائیں، سارہ","kind":"positive"}],"common_mistakes":[{"wrong":"hallo ben, ich habe zeit am samstag.","right":"Hallo Ben, ich habe am Samstag Zeit.","why_en":"Capitalise names and nouns; put the time phrase after the verb.","why_ur":"نام اور اسم بڑے حروف میں لکھیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which closing is informal?","answer":"Viele Grüße","explanation":"Viele Grüße works with friends and acquaintances."},{"type":"fill_blank","prompt":"___ Anna, wie geht es dir?","answer":"Liebe","explanation":"Liebe + female name."},{"type":"short_answer","prompt":"Write one sentence inviting a friend for coffee.","answer":"Hast du Lust auf einen Kaffee?","explanation":"Hast du Lust auf …? = Do you feel like …?"}],"summary_en":"Write a greeting, an invitation or a short message of 4-6 sentences.","summary_ur":"خلاصہ: مختصر جرمن پیغام لکھنا۔"}$ga$::jsonb, 12, 2, true),
    ('a1-m7-speaking', 'Speaking with confidence', 'practice', 'Prepare and deliver short A1 answers about yourself and your day.', $ga${"objectives":["Answer five common A1 questions.","Use filler phrases to gain time.","Self-correct without stopping."],"explanation":{"en":"Speak in short sentences and do not fear mistakes. Learn five answers by heart: name, origin, home, job/studies and hobby. Use 'Also …' or 'Moment …' while you think.","ur":"اس سبق میں آپ اعتماد سے جرمن بولنا سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Question → short answer + one detail","rules":[{"title":"Core answers","detail_en":"Ich heiße …, Ich komme aus …, Ich wohne in …, Ich arbeite als …, In meiner Freizeit …","detail_ur":""},{"title":"Gaining time","detail_en":"Also … / Moment bitte … / Wie sagt man …?","detail_ur":""},{"title":"Self-correction","detail_en":"Ich habe … äh, ich bin … — correct yourself and continue.","detail_ur":""}],"examples":[{"de":"In meiner Freizeit lese ich gern.","en":"In my free time I like reading.","ur":"فرصت کے وقت میں پڑھنا پسند کرتا ہوں۔","kind":"positive"},{"de":"Ich arbeite als Verkäufer.","en":"I work as a sales assistant.","ur":"میں سیلز اسسٹنٹ کے طور پر کام کرتا ہوں۔","kind":"positive"},{"de":"Kannst du das bitte wiederholen?","en":"Can you repeat that, please?","ur":"کیا آپ اسے دوبارہ کہہ سکتے ہیں؟","kind":"positive"}],"common_mistakes":[{"wrong":"Ich bin wohne in Berlin.","right":"Ich wohne in Berlin.","why_en":"Use one verb: either sein or wohnen, not both.","why_ur":"ایک ہی فعل استعمال کریں۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which phrase buys you thinking time?","answer":"Moment bitte …","explanation":"Moment bitte = one moment, please."},{"type":"fill_blank","prompt":"In meiner ___ spiele ich Fußball. (free time)","answer":"Freizeit","explanation":"die Freizeit = free time."},{"type":"short_answer","prompt":"Answer: Woher kommst du?","answer":"Ich komme aus …","explanation":"Use kommen aus."}],"summary_en":"Prepare and deliver short A1 answers about yourself and your day.","summary_ur":"خلاصہ: اعتماد سے جرمن بولنا۔"}$ga$::jsonb, 12, 3, true),
    ('a1-m7-mock-exam', 'A1 mock exam', 'assessment', 'Practise the format of an A1 exam: reading, listening, writing and speaking.', $ga${"objectives":["Understand the four A1 exam parts.","Manage your time in each part.","Identify what to revise next."],"explanation":{"en":"A typical A1 exam tests reading, listening, writing and speaking. Do the easy questions first, read the task twice and leave time to check your writing.","ur":"اس سبق میں آپ A1 ماک امتحان سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Reading → Listening → Writing → Speaking","rules":[{"title":"Reading","detail_en":"Short notices, emails and adverts. Find specific information.","detail_ur":""},{"title":"Listening","detail_en":"Short announcements and conversations. Listen twice if allowed.","detail_ur":""},{"title":"Writing","detail_en":"A short message or form. Include all required points.","detail_ur":""},{"title":"Speaking","detail_en":"Introduce yourself, ask and answer simple questions.","detail_ur":""}],"examples":[{"de":"Lesen Sie die Aufgabe genau.","en":"Read the task carefully.","ur":"ہدایت غور سے پڑھیں۔","kind":"positive"},{"de":"Schreiben Sie 4 bis 6 Sätze.","en":"Write 4 to 6 sentences.","ur":"چار سے چھ جملے لکھیں۔","kind":"positive"},{"de":"Sprechen Sie langsam und deutlich.","en":"Speak slowly and clearly.","ur":"آہستہ اور واضح بولیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"I will write one long complicated sentence.","right":"Write several short, correct sentences.","why_en":"At A1, short correct sentences score better than long risky ones.","why_ur":"A1 میں مختصر اور درست جملے بہتر ہیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which part usually comes first in the exam?","answer":"Reading","explanation":"Most A1 exams start with reading or listening; check your exam's order."},{"type":"fill_blank","prompt":"In writing, include all ___ from the task.","answer":"points / information","explanation":"Missing content loses marks."},{"type":"short_answer","prompt":"What should you do before writing?","answer":"Read the task twice and plan.","explanation":"Planning prevents missing information."}],"summary_en":"Practise the format of an A1 exam: reading, listening, writing and speaking.","summary_ur":"خلاصہ: A1 ماک امتحان۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A1'
  and m.module_number = 7
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- ---------------------------------------------------------------------------
-- Grammar topics
-- ---------------------------------------------------------------------------
insert into public.grammar_topics
  (level_code, slug, title, description, key_points, sort_order, is_published)
values
  ('A1', 'a1-present-regular-verbs', 'Regular verbs in the present tense', 'Remove -en from the infinitive and add the personal ending for each pronoun.', $ga$["ich lerne, du lernst, er/sie/es lernt","wir lernen, ihr lernt, sie/Sie lernen","Verbs ending in -ten or -den add an extra -e: du arbeitest, er redet.","The verb always takes position two in a main clause."]$ga$::jsonb, 1, true),
  ('A1', 'a1-sein-haben', 'The verbs sein and haben', 'The two most important German verbs are irregular and must be memorised.', $ga$["sein: ich bin, du bist, er/sie/es ist, wir sind, ihr seid, sie/Sie sind","haben: ich habe, du hast, er/sie/es hat, wir haben, ihr habt, sie/Sie haben","Use sein for identity, origin, profession and states.","Use haben for possession and as a helper for the Perfekt."]$ga$::jsonb, 2, true),
  ('A1', 'a1-gender-articles', 'Gender and the articles der, die, das', 'Every German noun has a grammatical gender, and the article must match it.', $ga$["Masculine: der Tisch. Feminine: die Lampe. Neuter: das Buch.","Always learn a noun together with its article.","Plural nouns always use die: die Tische, die Lampen, die Bücher.","Gender is grammatical; it does not always match the meaning of the word."]$ga$::jsonb, 3, true),
  ('A1', 'a1-indefinite-articles', 'Indefinite articles ein and eine', 'Use ein or eine when you introduce something for the first time.', $ga$["der Tisch → ein Tisch, die Lampe → eine Lampe, das Buch → ein Buch","There is no plural indefinite article: Das sind Bücher.","Negate a noun with kein/keine: Das ist kein Tisch.","ein/eine also means 'one' when counting."]$ga$::jsonb, 4, true),
  ('A1', 'a1-plural-forms', 'German plural forms', 'German nouns form the plural in several patterns; learn each noun with its plural.', $ga$["Common endings: -e (Tische), -er (Kinder), -n/-en (Lampen), -s (Autos).","Some nouns do not change: Lehrer → Lehrer.","Many feminine nouns add -n or -en.","The plural article is always die."]$ga$::jsonb, 5, true),
  ('A1', 'a1-nominative-accusative', 'Nominative and accusative', 'The subject is nominative; the direct object is accusative. Only masculine articles change.', $ga$["Nominative: der / die / das. Accusative: den / die / das.","Only masculine changes: der Tisch → Ich sehe den Tisch.","ein → einen for masculine: Ich habe einen Bruder.","Personal pronouns change too: ich → mich, du → dich, er → ihn."]$ga$::jsonb, 6, true),
  ('A1', 'a1-word-order', 'Verb-second word order', 'In a German main clause, the conjugated verb is always the second element.', $ga$["Ich trinke heute Kaffee.","Heute trinke ich Kaffee. (The verb stays second.)","Time expressions can move to position one without changing the verb position.","Yes/no questions start with the verb: Trinkst du Kaffee?"]$ga$::jsonb, 7, true),
  ('A1', 'a1-questions', 'Yes/no questions and W-questions', 'Form questions by moving the verb to the front or by starting with a question word.', $ga$["Yes/no question: Verb + subject + ...? — Kommst du aus Pakistan?","W-words: wer, was, wo, woher, wohin, wann, wie, warum.","In W-questions the question word comes first and the verb second.","Answer yes/no questions with Ja, Nein or Doch."]$ga$::jsonb, 8, true),
  ('A1', 'a1-negation', 'Negation with nicht and kein', 'Use nicht to negate verbs, adjectives and whole sentences; use kein to negate nouns.', $ga$["Ich arbeite nicht heute. / Das ist nicht teuer.","Ich habe kein Auto. / Sie hat keine Zeit.","kein follows the same endings as ein: keinen, keine, kein.","Do not use nicht with a noun that has ein/eine; use kein."]$ga$::jsonb, 9, true),
  ('A1', 'a1-modal-verbs', 'Modal verbs', 'Modal verbs change the sentence: the main verb goes to the end in the infinitive.', $ga$["können, müssen, wollen, möchten, dürfen, sollen","ich kann, du kannst, er kann, wir können, ihr könnt, sie können","Ich kann heute nicht kommen.","Möchten is the polite form for requests and wishes."]$ga$::jsonb, 10, true),
  ('A1', 'a1-separable-verbs', 'Separable verbs', 'Some verbs split: the prefix moves to the end of the sentence.', $ga$["aufstehen → Ich stehe um sieben Uhr auf.","einkaufen → Wir kaufen im Supermarkt ein.","Infinitive and subordinate clauses keep the verb together.","Common prefixes: auf-, an-, aus-, ein-, mit-, zu-."]$ga$::jsonb, 11, true),
  ('A1', 'a1-prepositions', 'Everyday prepositions', 'Learn the common prepositions together with the case they require.', $ga$["Dative: aus, bei, mit, nach, seit, von, zu.","Accusative: durch, für, gegen, ohne, um.","Two-way: in, an, auf, über, unter, vor, hinter, neben, zwischen.","Contractions: im, am, ins, ans, zum, zur."]$ga$::jsonb, 12, true)
on conflict (level_code, slug) do update
  set title = excluded.title,
      description = excluded.description,
      key_points = excluded.key_points,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- ---------------------------------------------------------------------------
-- Vocabulary
-- ---------------------------------------------------------------------------
insert into public.vocabulary
  (level_code, category, german_word, article, plural_form, part_of_speech,
   english_meaning, urdu_meaning, example_sentence, example_translation_en,
   example_translation_ur, is_published)
values
  ('A1', 'Greetings & basics', 'Hallo', null, null, 'phrase', 'hello', 'ہیلو', 'Hallo, ich heiße Ali.', 'Hello, my name is Ali.', '', true),
  ('A1', 'Greetings & basics', 'Guten Morgen', null, null, 'phrase', 'good morning', 'صبح بخیر', 'Guten Morgen, Frau Weber.', 'Good morning, Ms Weber.', '', true),
  ('A1', 'Greetings & basics', 'bitte', null, null, 'adverb', 'please / you''re welcome', 'براہِ کرم', 'Ein Wasser, bitte.', 'A water, please.', '', true),
  ('A1', 'Greetings & basics', 'danke', null, null, 'phrase', 'thank you', 'شکریہ', 'Danke für die Hilfe.', 'Thank you for the help.', '', true),
  ('A1', 'Greetings & basics', 'ja', null, null, 'adverb', 'yes', 'ہاں', 'Ja, das ist richtig.', 'Yes, that is correct.', '', true),
  ('A1', 'Greetings & basics', 'nein', null, null, 'adverb', 'no', 'نہیں', 'Nein, danke.', 'No, thank you.', '', true),
  ('A1', 'Greetings & basics', 'Entschuldigung', null, null, 'phrase', 'excuse me / sorry', 'معاف کیجیے', 'Entschuldigung, wo ist der Bahnhof?', 'Excuse me, where is the train station?', '', true),
  ('A1', 'Greetings & basics', 'tschüss', null, null, 'phrase', 'bye', 'الوداع', 'Tschüss, bis morgen!', 'Bye, see you tomorrow!', '', true),
  ('A1', 'Family', 'Mutter', 'die', 'Mütter', 'noun', 'mother', 'والدہ', 'Meine Mutter heißt Fatima.', 'My mother is called Fatima.', '', true),
  ('A1', 'Family', 'Vater', 'der', 'Väter', 'noun', 'father', 'والد', 'Mein Vater arbeitet in der Stadt.', 'My father works in the city.', '', true),
  ('A1', 'Family', 'Schwester', 'die', '-n', 'noun', 'sister', 'بہن', 'Ich habe eine Schwester.', 'I have a sister.', '', true),
  ('A1', 'Family', 'Bruder', 'der', 'Brüder', 'noun', 'brother', 'بھائی', 'Mein Bruder ist zehn Jahre alt.', 'My brother is ten years old.', '', true),
  ('A1', 'Family', 'Familie', 'die', '-n', 'noun', 'family', 'خاندان', 'Meine Familie ist klein.', 'My family is small.', '', true),
  ('A1', 'Family', 'Kind', 'das', '-er', 'noun', 'child', 'بچہ', 'Das Kind spielt im Garten.', 'The child is playing in the garden.', '', true),
  ('A1', 'Family', 'Eltern', 'die', 'Eltern', 'noun', 'parents', 'والدین', 'Meine Eltern wohnen in Lahore.', 'My parents live in Lahore.', '', true),
  ('A1', 'Family', 'Sohn', 'der', 'Söhne', 'noun', 'son', 'بیٹا', 'Ihr Sohn lernt Deutsch.', 'Her son is learning German.', '', true),
  ('A1', 'Food & drink', 'Brot', 'das', '-e', 'noun', 'bread', 'روٹی', 'Ich esse Brot mit Käse.', 'I eat bread with cheese.', '', true),
  ('A1', 'Food & drink', 'Käse', 'der', null, 'noun', 'cheese', 'پنیر', 'Der Käse kostet drei Euro.', 'The cheese costs three euros.', '', true),
  ('A1', 'Food & drink', 'Wasser', 'das', null, 'noun', 'water', 'پانی', 'Ich trinke gern Wasser.', 'I like drinking water.', '', true),
  ('A1', 'Food & drink', 'Kaffee', 'der', '-s', 'noun', 'coffee', 'کافی', 'Möchtest du einen Kaffee?', 'Would you like a coffee?', '', true),
  ('A1', 'Food & drink', 'Apfel', 'der', 'Äpfel', 'noun', 'apple', 'سیب', 'Der Apfel ist rot.', 'The apple is red.', '', true),
  ('A1', 'Food & drink', 'Milch', 'die', null, 'noun', 'milk', 'دودھ', 'Die Milch ist im Kühlschrank.', 'The milk is in the fridge.', '', true),
  ('A1', 'Food & drink', 'Ei', 'das', '-er', 'noun', 'egg', 'انڈا', 'Zum Frühstück esse ich ein Ei.', 'For breakfast I eat an egg.', '', true),
  ('A1', 'Food & drink', 'Tee', 'der', '-s', 'noun', 'tea', 'چائے', 'Ich trinke Tee mit Zucker.', 'I drink tea with sugar.', '', true),
  ('A1', 'Home', 'Haus', 'das', 'Häuser', 'noun', 'house', 'گھر', 'Das Haus ist sehr alt.', 'The house is very old.', '', true),
  ('A1', 'Home', 'Wohnung', 'die', '-en', 'noun', 'flat / apartment', 'اپارٹمنٹ', 'Die Wohnung hat zwei Zimmer.', 'The flat has two rooms.', '', true),
  ('A1', 'Home', 'Zimmer', 'das', '-', 'noun', 'room', 'کمرہ', 'Mein Zimmer ist klein.', 'My room is small.', '', true),
  ('A1', 'Home', 'Küche', 'die', '-n', 'noun', 'kitchen', 'باورچی خانہ', 'Die Küche ist modern.', 'The kitchen is modern.', '', true),
  ('A1', 'Home', 'Tisch', 'der', '-e', 'noun', 'table', 'میز', 'Das Buch liegt auf dem Tisch.', 'The book is on the table.', '', true),
  ('A1', 'Home', 'Stuhl', 'der', 'Stühle', 'noun', 'chair', 'کرسی', 'Der Stuhl ist bequem.', 'The chair is comfortable.', '', true),
  ('A1', 'Home', 'Bett', 'das', '-en', 'noun', 'bed', 'بستر', 'Ich schlafe im Bett.', 'I sleep in the bed.', '', true),
  ('A1', 'Home', 'Fenster', 'das', '-', 'noun', 'window', 'کھڑکی', 'Das Fenster ist offen.', 'The window is open.', '', true),
  ('A1', 'Time & days', 'Tag', 'der', '-e', 'noun', 'day', 'دن', 'Der Tag beginnt um sieben Uhr.', 'The day starts at seven.', '', true),
  ('A1', 'Time & days', 'Woche', 'die', '-n', 'noun', 'week', 'ہفتہ', 'Nächste Woche beginnt der Kurs.', 'The course starts next week.', '', true),
  ('A1', 'Time & days', 'Monat', 'der', '-e', 'noun', 'month', 'مہینہ', 'Der Monat hat dreißig Tage.', 'The month has thirty days.', '', true),
  ('A1', 'Time & days', 'Jahr', 'das', '-e', 'noun', 'year', 'سال', 'Ich lerne seit einem Jahr Deutsch.', 'I have been learning German for a year.', '', true),
  ('A1', 'Time & days', 'heute', null, null, 'adverb', 'today', 'آج', 'Heute ist Montag.', 'Today is Monday.', '', true),
  ('A1', 'Time & days', 'morgen', null, null, 'adverb', 'tomorrow', 'کل (آنے والا)', 'Morgen fahre ich nach Berlin.', 'Tomorrow I am going to Berlin.', '', true),
  ('A1', 'Time & days', 'gestern', null, null, 'adverb', 'yesterday', 'کل (گزرا ہوا)', 'Gestern war ich zu Hause.', 'Yesterday I was at home.', '', true),
  ('A1', 'Time & days', 'Uhr', 'die', '-en', 'noun', 'clock / o''clock', 'گھڑی', 'Es ist acht Uhr.', 'It is eight o''clock.', '', true),
  ('A1', 'Numbers', 'eins', null, null, 'number', 'one', 'ایک', 'Ich habe eins, zwei, drei.', 'I have one, two, three.', '', true),
  ('A1', 'Numbers', 'zwei', null, null, 'number', 'two', 'دو', 'Zwei Kaffee, bitte.', 'Two coffees, please.', '', true),
  ('A1', 'Numbers', 'drei', null, null, 'number', 'three', 'تین', 'Drei Kinder spielen hier.', 'Three children are playing here.', '', true),
  ('A1', 'Numbers', 'vier', null, null, 'number', 'four', 'چار', 'Der Tisch hat vier Stühle.', 'The table has four chairs.', '', true),
  ('A1', 'Numbers', 'fünf', null, null, 'number', 'five', 'پانچ', 'Das kostet fünf Euro.', 'That costs five euros.', '', true),
  ('A1', 'Numbers', 'zehn', null, null, 'number', 'ten', 'دس', 'Ich wohne zehn Minuten entfernt.', 'I live ten minutes away.', '', true),
  ('A1', 'Numbers', 'zwanzig', null, null, 'number', 'twenty', 'بیس', 'Der Kurs beginnt um zwanzig Uhr.', 'The course starts at eight pm.', '', true),
  ('A1', 'Numbers', 'hundert', null, null, 'number', 'hundred', 'سو', 'Das kostet hundert Euro.', 'That costs one hundred euros.', '', true),
  ('A1', 'Travel & places', 'Bahnhof', 'der', 'Bahnhöfe', 'noun', 'train station', 'ریلوے اسٹیشن', 'Der Bahnhof ist dort rechts.', 'The train station is over there on the right.', '', true),
  ('A1', 'Travel & places', 'Zug', 'der', 'Züge', 'noun', 'train', 'ٹرین', 'Der Zug fährt um neun Uhr.', 'The train leaves at nine.', '', true),
  ('A1', 'Travel & places', 'Straße', 'die', '-n', 'noun', 'street', 'سڑک', 'Ich wohne in dieser Straße.', 'I live on this street.', '', true),
  ('A1', 'Travel & places', 'Stadt', 'die', 'Städte', 'noun', 'city', 'شہر', 'München ist eine große Stadt.', 'Munich is a big city.', '', true),
  ('A1', 'Travel & places', 'Hotel', 'das', '-s', 'noun', 'hotel', 'ہوٹل', 'Das Hotel ist im Zentrum.', 'The hotel is in the centre.', '', true),
  ('A1', 'Travel & places', 'Bus', 'der', '-se', 'noun', 'bus', 'بس', 'Ich fahre mit dem Bus.', 'I travel by bus.', '', true),
  ('A1', 'Travel & places', 'Apotheke', 'die', '-n', 'noun', 'pharmacy', 'فارمیسی', 'Die Apotheke ist neben dem Supermarkt.', 'The pharmacy is next to the supermarket.', '', true),
  ('A1', 'Travel & places', 'Supermarkt', 'der', 'Supermärkte', 'noun', 'supermarket', 'سپر مارکیٹ', 'Der Supermarkt ist heute offen.', 'The supermarket is open today.', '', true),
  ('A1', 'Body & health', 'Kopf', 'der', 'Köpfe', 'noun', 'head', 'سر', 'Mein Kopf tut weh.', 'My head hurts.', '', true),
  ('A1', 'Body & health', 'Hand', 'die', 'Hände', 'noun', 'hand', 'ہاتھ', 'Wasch dir die Hände.', 'Wash your hands.', '', true),
  ('A1', 'Body & health', 'Auge', 'das', '-n', 'noun', 'eye', 'آنکھ', 'Sie hat schöne Augen.', 'She has beautiful eyes.', '', true),
  ('A1', 'Body & health', 'Arzt', 'der', 'Ärzte', 'noun', 'doctor', 'ڈاکٹر', 'Ich gehe zum Arzt.', 'I am going to the doctor.', '', true),
  ('A1', 'Body & health', 'Ärztin', 'die', '-nen', 'noun', 'female doctor', 'خاتون ڈاکٹر', 'Die Ärztin ist sehr freundlich.', 'The doctor is very friendly.', '', true),
  ('A1', 'Body & health', 'krank', null, null, 'adjective', 'ill', 'بیمار', 'Ich bin heute krank.', 'I am ill today.', '', true),
  ('A1', 'Body & health', 'gesund', null, null, 'adjective', 'healthy', 'صحت مند', 'Obst ist gesund.', 'Fruit is healthy.', '', true),
  ('A1', 'Body & health', 'Termin', 'der', '-e', 'noun', 'appointment', 'ملاقات کا وقت', 'Ich habe morgen einen Termin.', 'I have an appointment tomorrow.', '', true),
  ('A1', 'Common verbs', 'sein', null, null, 'verb', 'to be', 'ہونا', 'Ich bin Student.', 'I am a student.', '', true),
  ('A1', 'Common verbs', 'haben', null, null, 'verb', 'to have', 'کے پاس ہونا', 'Wir haben Zeit.', 'We have time.', '', true),
  ('A1', 'Common verbs', 'gehen', null, null, 'verb', 'to go', 'جانا', 'Ich gehe nach Hause.', 'I am going home.', '', true),
  ('A1', 'Common verbs', 'kommen', null, null, 'verb', 'to come', 'آنا', 'Woher kommst du?', 'Where do you come from?', '', true),
  ('A1', 'Common verbs', 'wohnen', null, null, 'verb', 'to live', 'رہنا', 'Ich wohne in Berlin.', 'I live in Berlin.', '', true),
  ('A1', 'Common verbs', 'lernen', null, null, 'verb', 'to learn', 'سیکھنا', 'Wir lernen Deutsch.', 'We are learning German.', '', true),
  ('A1', 'Common verbs', 'arbeiten', null, null, 'verb', 'to work', 'کام کرنا', 'Sie arbeitet im Büro.', 'She works in an office.', '', true),
  ('A1', 'Common verbs', 'sprechen', null, null, 'verb', 'to speak', 'بولنا', 'Sprechen Sie Englisch?', 'Do you speak English?', '', true),
  ('A1', 'Adjectives', 'gut', null, null, 'adjective', 'good', 'اچھا', 'Das Essen ist gut.', 'The food is good.', '', true),
  ('A1', 'Adjectives', 'schlecht', null, null, 'adjective', 'bad', 'برا', 'Das Wetter ist schlecht.', 'The weather is bad.', '', true),
  ('A1', 'Adjectives', 'groß', null, null, 'adjective', 'big / tall', 'بڑا', 'Die Stadt ist groß.', 'The city is big.', '', true),
  ('A1', 'Adjectives', 'klein', null, null, 'adjective', 'small', 'چھوٹا', 'Die Wohnung ist klein.', 'The flat is small.', '', true),
  ('A1', 'Adjectives', 'alt', null, null, 'adjective', 'old', 'پرانا / بوڑھا', 'Mein Handy ist alt.', 'My phone is old.', '', true),
  ('A1', 'Adjectives', 'neu', null, null, 'adjective', 'new', 'نیا', 'Ich habe ein neues Buch.', 'I have a new book.', '', true),
  ('A1', 'Adjectives', 'teuer', null, null, 'adjective', 'expensive', 'مہنگا', 'Das Hotel ist zu teuer.', 'The hotel is too expensive.', '', true),
  ('A1', 'Adjectives', 'billig', null, null, 'adjective', 'cheap', 'سستا', 'Der Bus ist billig.', 'The bus is cheap.', '', true)
on conflict (level_code, (lower(german_word)), (coalesce(article, ''))) do update
  set category = excluded.category,
      plural_form = excluded.plural_form,
      part_of_speech = excluded.part_of_speech,
      english_meaning = excluded.english_meaning,
      urdu_meaning = excluded.urdu_meaning,
      example_sentence = excluded.example_sentence,
      example_translation_en = excluded.example_translation_en,
      example_translation_ur = excluded.example_translation_ur,
      is_published = excluded.is_published,
      updated_at = now();

-- ---------------------------------------------------------------------------
-- Verify
-- ---------------------------------------------------------------------------
select 'modules' as table_name, count(*) as a1_rows
from public.modules where level_code = 'A1'
union all
select 'lessons', count(*)
from public.lessons l
join public.modules m on m.id = l.module_id
where m.level_code = 'A1'
union all
select 'vocabulary', count(*)
from public.vocabulary where level_code = 'A1'
union all
select 'grammar_topics', count(*)
from public.grammar_topics where level_code = 'A1'
order by table_name;

commit;

-- =============================================================================
-- GermanAI A2 curriculum seed
-- =============================================================================
-- Generated by scripts/build_seed_sql.py -- do not edit by hand.
-- Source: curriculum/a2/ (reviewed JSON).
--
-- Contents: 7 modules, 28 lessons,
--           80 vocabulary items, 12 grammar topics.
--
-- Apply after database/migrations/0001_initial_schema.sql and
-- 0002_rls_policies.sql, in the Supabase SQL editor. The script is idempotent:
-- re-running it updates authored content in place without touching learner data.
--
-- The seed uses only the Postgres connection of the SQL editor. The deployed
-- Streamlit app never needs a service-role key.
-- =============================================================================

begin;

-- Reference level (also seeded by migration 0001).
insert into public.cefr_levels (code, name, description, sort_order, is_active)
values ('A2', 'A2 - Elementary', 'CEFR A2: frequent expressions on familiar topics.', 2, true)
on conflict (code) do update
  set name = excluded.name,
      description = excluded.description,
      sort_order = excluded.sort_order,
      is_active = true;

-- ---------------------------------------------------------------------------
-- Modules
-- ---------------------------------------------------------------------------
insert into public.modules
  (level_code, module_number, title, description, estimated_minutes, sort_order, is_published)
values
  ('A2', 1, 'Grammar Development', 'The dative case, two-way prepositions and reflexive verbs.', 48, 1, true),
  ('A2', 2, 'Verb Tenses', 'Perfekt, Präteritum and the future — talking about past and future.', 48, 2, true),
  ('A2', 3, 'Sentence Structures', 'Subordinate clauses, connectors and complex sentences.', 48, 3, true),
  ('A2', 4, 'Advanced Everyday Grammar', 'Comparatives, adjective endings, the imperative and prepositions.', 48, 4, true),
  ('A2', 5, 'A2 Vocabulary', 'Thematic vocabulary for education, work, travel, health, housing and technology.', 48, 5, true),
  ('A2', 6, 'Communication Skills', 'Longer conversations: experiences, plans, health, housing and work.', 48, 6, true),
  ('A2', 7, 'A2 Examination Preparation', 'Exam strategy and integrated practice for grammar, vocabulary, skills and the mock exam.', 48, 7, true)
on conflict (level_code, module_number) do update
  set title = excluded.title,
      description = excluded.description,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 1: Grammar Development
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a2-m1-dative', 'The dative case', 'grammar', 'Use the dative for indirect objects and after common dative verbs and prepositions.', $ga${"objectives":["Form the dative articles.","Use dative pronouns.","Recognise verbs and prepositions that take the dative."],"explanation":{"en":"The dative marks the receiver of something: 'Ich gebe dem Mann das Buch'. Masculine and neuter articles change to dem/einem, feminine stays der/einer, plural becomes den + -n on the noun.","ur":"اس سبق میں آپ داتیو کیس اور اس کا استعمال سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"subject + verb + dative person + accusative thing","rules":[{"title":"Articles","detail_en":"der → dem, das → dem, die → der, die (pl) → den + noun -n. ein → einem, eine → einer, keine → keinen + noun -n.","detail_ur":""},{"title":"Pronouns","detail_en":"mir, dir, ihm, ihr, ihm, uns, euch, ihnen/Ihnen.","detail_ur":""},{"title":"Dative verbs","detail_en":"helfen, danken, gefallen, gehören, passen, schmecken, antworten, folgen.","detail_ur":""},{"title":"Dative prepositions","detail_en":"aus, bei, mit, nach, seit, von, zu, gegenüber.","detail_ur":""}],"examples":[{"de":"Ich helfe meinem Bruder.","en":"I help my brother.","ur":"میں اپنے بھائی کی مدد کرتا ہوں۔","kind":"positive"},{"de":"Das Buch gehört der Lehrerin.","en":"The book belongs to the teacher.","ur":"کتاب ٹیچر کی ہے۔","kind":"positive"},{"de":"Wir fahren mit dem Bus.","en":"We travel by bus.","ur":"ہم بس سے سفر کرتے ہیں۔","kind":"positive"},{"de":"Kannst du mir bitte helfen?","en":"Can you please help me?","ur":"کیا آپ میری مدد کر سکتے ہیں؟","kind":"positive"}],"common_mistakes":[{"wrong":"Ich helfe mein Bruder.","right":"Ich helfe meinem Bruder.","why_en":"helfen takes the dative; mein becomes meinem.","why_ur":"helfen کے بعد داتیو آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Ich danke ___ Frau. (die)","answer":"der","explanation":"Feminine dative = der."},{"type":"fill_blank","prompt":"Wir fahren mit ___ Zug. (der)","answer":"dem","explanation":"mit + dative; der → dem."},{"type":"short_answer","prompt":"Rewrite in the dative: Ich helfe mein Vater.","answer":"Ich helfe meinem Vater.","explanation":"Vater is masculine dative."}],"summary_en":"Use the dative for indirect objects and after common dative verbs and prepositions.","summary_ur":"خلاصہ: داتیو کیس اور اس کا استعمال۔"}$ga$::jsonb, 12, 1, true),
    ('a2-m1-acc-dative', 'Accusative vs dative', 'grammar', 'Choose the right case for direct and indirect objects.', $ga${"objectives":["Identify the direct and indirect object.","Use dative for the receiver and accusative for the thing.","Apply the pattern to common verbs."],"explanation":{"en":"Many verbs take two objects: a person (dative) and a thing (accusative). Word order is usually dative person before accusative thing, but a pronoun comes first.","ur":"اس سبق میں آپ اکیوزیٹیو اور داتیو میں فرق سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"verb + dative person + accusative thing","rules":[{"title":"Two-object verbs","detail_en":"geben, schenken, zeigen, bringen, schicken, erklären, empfehlen.","detail_ur":""},{"title":"Pronoun order","detail_en":"Ich gebe es ihm (accusative pronoun before dative pronoun).","detail_ur":""},{"title":"Only one object","detail_en":"Some verbs take only dative (helfen) or only accusative (sehen).","detail_ur":""}],"examples":[{"de":"Ich gebe dem Kind einen Apfel.","en":"I give the child an apple.","ur":"میں بچے کو سیب دیتا ہوں۔","kind":"positive"},{"de":"Sie zeigt mir die Fotos.","en":"She shows me the photos.","ur":"وہ مجھے تصویریں دکھاتی ہے۔","kind":"positive"},{"de":"Wir schenken ihr ein Buch.","en":"We give her a book.","ur":"ہم اسے ایک کتاب تحفے میں دیتے ہیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich gebe das Kind einen Apfel.","right":"Ich gebe dem Kind einen Apfel.","why_en":"The child receives the apple, so it is dative.","why_ur":"بچہ وصول کرنے والا ہے، اس لیے داتیو۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Ich zeige ___ Mann das Foto. (der)","answer":"dem","explanation":"The man receives the photo → dative."},{"type":"fill_blank","prompt":"Sie bringt ___ Kind ein Geschenk. (das)","answer":"dem","explanation":"Neuter dative = dem."},{"type":"short_answer","prompt":"Rewrite with a pronoun: Ich gebe dem Mann das Buch.","answer":"Ich gebe es ihm.","explanation":"Accusative pronoun es before dative ihm."}],"summary_en":"Choose the right case for direct and indirect objects.","summary_ur":"خلاصہ: اکیوزیٹیو اور داتیو میں فرق۔"}$ga$::jsonb, 12, 2, true),
    ('a2-m1-two-way', 'Two-way prepositions', 'grammar', 'Choose accusative for movement and dative for position with the nine two-way prepositions.', $ga${"objectives":["Name the two-way prepositions.","Use accusative after 'wohin' (movement).","Use dative after 'wo' (position)."],"explanation":{"en":"The prepositions an, auf, hinter, in, neben, über, unter, vor and zwischen take the accusative when there is movement towards a destination, and the dative when something is already in a position.","ur":"اس سبق میں آپ دو کیس والے حروفِ جار سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"wohin? → accusative · wo? → dative","rules":[{"title":"Movement","detail_en":"Ich gehe in die Küche. Ich lege das Buch auf den Tisch.","detail_ur":""},{"title":"Position","detail_en":"Ich bin in der Küche. Das Buch liegt auf dem Tisch.","detail_ur":""},{"title":"Contractions","detail_en":"in + dem = im, in + das = ins, an + dem = am, an + das = ans.","detail_ur":""}],"examples":[{"de":"Ich gehe ins Kino.","en":"I am going to the cinema.","ur":"میں سنیما جا رہا ہوں۔","kind":"positive"},{"de":"Ich bin im Kino.","en":"I am at the cinema.","ur":"میں سنیما میں ہوں۔","kind":"positive"},{"de":"Die Katze schläft unter dem Tisch.","en":"The cat is sleeping under the table.","ur":"بلی میز کے نیچے سو رہی ہے۔","kind":"positive"},{"de":"Stell die Flasche auf den Tisch.","en":"Put the bottle on the table.","ur":"بوتل میز پر رکھیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich bin in die Küche.","right":"Ich bin in der Küche.","why_en":"Position uses the dative.","why_ur":"جگہ بتانے کے لیے داتیو آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Ich gehe ___ Schule. (die)","answer":"in die","explanation":"Movement → accusative."},{"type":"fill_blank","prompt":"Das Buch liegt auf ___ Tisch. (der)","answer":"dem","explanation":"Position → dative."},{"type":"short_answer","prompt":"Translate: I am going to the station.","answer":"Ich gehe zum Bahnhof.","explanation":"zu + dative contracts to zum."}],"summary_en":"Choose accusative for movement and dative for position with the nine two-way prepositions.","summary_ur":"خلاصہ: دو کیس والے حروفِ جار۔"}$ga$::jsonb, 12, 3, true),
    ('a2-m1-reflexive', 'Reflexive verbs', 'grammar', 'Talk about routines, feelings and relationships with reflexive verbs.', $ga${"objectives":["Use reflexive pronouns in the accusative and dative.","Conjugate common reflexive verbs.","Place the reflexive pronoun correctly."],"explanation":{"en":"Reflexive verbs refer back to the subject: 'Ich freue mich'. The reflexive pronoun is mich, dich, sich, uns, euch, sich. Some verbs use a dative reflexive pronoun when there is another object.","ur":"اس سبق میں آپ ریفلکسیو فعل سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"subject + verb + reflexive pronoun","rules":[{"title":"Accusative reflexive","detail_en":"sich freuen, sich waschen, sich anziehen, sich interessieren für, sich erinnern an.","detail_ur":""},{"title":"Dative reflexive","detail_en":"sich die Zähne putzen, sich die Haare waschen, sich etwas wünschen.","detail_ur":""},{"title":"Word order","detail_en":"In a main clause the pronoun follows the verb: Ich freue mich. With a modal: Ich muss mich beeilen.","detail_ur":""}],"examples":[{"de":"Ich freue mich auf das Wochenende.","en":"I am looking forward to the weekend.","ur":"میں ہفتے کے آخر کا منتظر ہوں۔","kind":"positive"},{"de":"Er interessiert sich für Musik.","en":"He is interested in music.","ur":"وہ موسیقی میں دلچسپی رکھتا ہے۔","kind":"positive"},{"de":"Wir treffen uns um acht Uhr.","en":"We meet at eight o'clock.","ur":"ہم آٹھ بجے ملتے ہیں۔","kind":"positive"},{"de":"Ich putze mir die Zähne.","en":"I brush my teeth.","ur":"میں اپنے دانت صاف کرتا ہوں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich freue auf das Wochenende.","right":"Ich freue mich auf das Wochenende.","why_en":"The reflexive pronoun is required.","why_ur":"ریفلکسیو ضمیر لازمی ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Wir treffen ___ morgen.","answer":"uns","explanation":"wir → uns."},{"type":"fill_blank","prompt":"Er interessiert ___ für Sport.","answer":"sich","explanation":"er → sich."},{"type":"short_answer","prompt":"Translate: I am looking forward to the holiday.","answer":"Ich freue mich auf den Urlaub.","explanation":"sich freuen auf + accusative."}],"summary_en":"Talk about routines, feelings and relationships with reflexive verbs.","summary_ur":"خلاصہ: ریفلکسیو فعل۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A2'
  and m.module_number = 1
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 2: Verb Tenses
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a2-m2-perfekt-haben', 'Perfekt with haben', 'grammar', 'Talk about completed actions using haben + past participle.', $ga${"objectives":["Form regular past participles.","Use haben with most verbs.","Place the participle at the end."],"explanation":{"en":"The Perfekt is the normal spoken past. Most verbs use haben + participle: 'Ich habe gearbeitet'. Regular participles start with ge- and end in -t.","ur":"اس سبق میں آپ haben کے ساتھ ماضی قریب سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"haben + … + ge-…-t","rules":[{"title":"Regular participles","detail_en":"machen → gemacht, lernen → gelernt, arbeiten → gearbeitet, kaufen → gekauft.","detail_ur":""},{"title":"Irregular participles","detail_en":"sehen → gesehen, essen → gegessen, trinken → getrunken, schreiben → geschrieben.","detail_ur":""},{"title":"Word order","detail_en":"The participle goes to the end: Ich habe gestern einen Film gesehen.","detail_ur":""}],"examples":[{"de":"Ich habe gestern gearbeitet.","en":"I worked yesterday.","ur":"میں نے کل کام کیا۔","kind":"positive"},{"de":"Wir haben einen Film gesehen.","en":"We watched a film.","ur":"ہم نے ایک فلم دیکھی۔","kind":"positive"},{"de":"Hast du schon gegessen?","en":"Have you already eaten?","ur":"کیا تم کھانا کھا چکے ہو؟","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe gestern gearbeitet nicht.","right":"Ich habe gestern nicht gearbeitet.","why_en":"nicht comes before the participle.","why_ur":"نفی کرنے والا لفظ participle سے پہلے آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"What is the participle of 'kaufen'?","answer":"gekauft","explanation":"Regular: ge- + kauf + -t."},{"type":"fill_blank","prompt":"Ich habe Deutsch ___. (lernen)","answer":"gelernt","explanation":"Regular participle."},{"type":"short_answer","prompt":"Translate: I have eaten.","answer":"Ich habe gegessen.","explanation":"essen → gegessen."}],"summary_en":"Talk about completed actions using haben + past participle.","summary_ur":"خلاصہ: haben کے ساتھ ماضی قریب۔"}$ga$::jsonb, 12, 1, true),
    ('a2-m2-perfekt-sein', 'Perfekt with sein and participles', 'grammar', 'Use sein with movement and change-of-state verbs, and master irregular participles.', $ga${"objectives":["Choose haben or sein correctly.","Recognise movement and change-of-state verbs.","Use common irregular participles."],"explanation":{"en":"Use sein with verbs of movement from A to B (gehen, fahren, fliegen, kommen) and change of state (aufstehen, einschlafen, werden, bleiben). Most other verbs use haben.","ur":"اس سبق میں آپ sein کے ساتھ ماضی اور غیر باقاعدہ اسمِ مفعول سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"sein + … + participle","rules":[{"title":"sein verbs","detail_en":"gehen → ist gegangen, fahren → ist gefahren, kommen → ist gekommen, bleiben → ist geblieben, werden → ist geworden.","detail_ur":""},{"title":"Irregular participles","detail_en":"gehen → gegangen, fahren → gefahren, trinken → getrunken, sprechen → gesprochen, nehmen → genommen.","detail_ur":""},{"title":"No ge-","detail_en":"Verbs with inseparable prefixes keep no ge-: besuchen → besucht, verstehen → verstanden.","detail_ur":""}],"examples":[{"de":"Ich bin nach Berlin gefahren.","en":"I travelled to Berlin.","ur":"میں برلن گیا۔","kind":"positive"},{"de":"Sie ist um sieben Uhr aufgestanden.","en":"She got up at seven.","ur":"وہ سات بجے اٹھی۔","kind":"positive"},{"de":"Wir sind zu Hause geblieben.","en":"We stayed at home.","ur":"ہم گھر پر رہے۔","kind":"positive"},{"de":"Er hat mir geholfen.","en":"He helped me.","ur":"اس نے میری مدد کی۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe nach Berlin gefahren.","right":"Ich bin nach Berlin gefahren.","why_en":"Movement from A to B takes sein.","why_ur":"ایک جگہ سے دوسری جگہ جانے پر sein آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Wir ___ gestern ins Kino gegangen.","answer":"sind","explanation":"gehen is a movement verb → sein."},{"type":"fill_blank","prompt":"Ich bin zu Hause ___. (bleiben)","answer":"geblieben","explanation":"bleiben → geblieben."},{"type":"short_answer","prompt":"Translate: She has spoken German.","answer":"Sie hat Deutsch gesprochen.","explanation":"sprechen takes haben."}],"summary_en":"Use sein with movement and change-of-state verbs, and master irregular participles.","summary_ur":"خلاصہ: sein کے ساتھ ماضی اور غیر باقاعدہ اسمِ مفعول۔"}$ga$::jsonb, 12, 2, true),
    ('a2-m2-praeteritum', 'Präteritum: written past', 'grammar', 'Use the simple past of sein, haben and modal verbs, and recognise narrative past forms.', $ga${"objectives":["Conjugate sein and haben in the Präteritum.","Use modal verbs in the Präteritum.","Recognise regular -te forms in stories."],"explanation":{"en":"The Präteritum is common in writing and with sein, haben and modal verbs even in speech: 'Ich war müde', 'Ich hatte keine Zeit', 'Ich musste arbeiten'.","ur":"اس سبق میں آپ ماضی سادہ (Präteritum) سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"verb stem + -te / irregular forms","rules":[{"title":"sein / haben","detail_en":"ich war, du warst, er war, wir waren, ihr wart, sie waren. ich hatte, du hattest, er hatte, wir hatten.","detail_ur":""},{"title":"Modals","detail_en":"können → konnte, müssen → musste, wollen → wollte, dürfen → durfte, sollen → sollte, mögen → mochte.","detail_ur":""},{"title":"Regular","detail_en":"machen → machte, lernen → lernte, wohnen → wohnte.","detail_ur":""}],"examples":[{"de":"Ich war gestern müde.","en":"I was tired yesterday.","ur":"میں کل تھکا ہوا تھا۔","kind":"positive"},{"de":"Wir hatten keine Zeit.","en":"We had no time.","ur":"ہمارے پاس وقت نہیں تھا۔","kind":"positive"},{"de":"Sie musste früh aufstehen.","en":"She had to get up early.","ur":"اسے جلدی اٹھنا پڑا۔","kind":"positive"},{"de":"Er wohnte damals in München.","en":"He lived in Munich at that time.","ur":"وہ اس وقت میونخ میں رہتا تھا۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe gestern müde gewesen.","right":"Ich war gestern müde.","why_en":"sein is normally used in the Präteritum, not the Perfekt.","why_ur":"sein عام طور پر Präteritum میں استعمال ہوتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Ich ___ keine Zeit. (haben, Präteritum)","answer":"hatte","explanation":"haben → hatte."},{"type":"fill_blank","prompt":"Er ___ nach Hause gehen. (müssen, Präteritum)","answer":"musste","explanation":"müssen → musste."},{"type":"short_answer","prompt":"Translate in the Präteritum: We were in Berlin.","answer":"Wir waren in Berlin.","explanation":"sein → waren."}],"summary_en":"Use the simple past of sein, haben and modal verbs, and recognise narrative past forms.","summary_ur":"خلاصہ: ماضی سادہ (Präteritum)۔"}$ga$::jsonb, 12, 3, true),
    ('a2-m2-future', 'Talking about the future', 'grammar', 'Express plans and predictions with werden + infinitive and the present tense.', $ga${"objectives":["Use werden + infinitive for plans and predictions.","Use the present tense with a future time word.","Distinguish intention from prediction."],"explanation":{"en":"German often uses the present tense plus a time word for the future: 'Morgen fahre ich nach Berlin'. Use 'werden + infinitive' for predictions, promises and formal plans.","ur":"اس سبق میں آپ مستقبل کا اظہار سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"werden + … + infinitive","rules":[{"title":"werden forms","detail_en":"ich werde, du wirst, er/sie/es wird, wir werden, ihr werdet, sie/Sie werden.","detail_ur":""},{"title":"Present + time","detail_en":"Nächste Woche beginne ich den Kurs. (very common)","detail_ur":""},{"title":"Predictions","detail_en":"Es wird morgen regnen. Das wird teuer.","detail_ur":""}],"examples":[{"de":"Ich werde nächstes Jahr Deutsch lernen.","en":"I will learn German next year.","ur":"میں اگلے سال جرمن سیکھوں گا۔","kind":"positive"},{"de":"Morgen fahre ich nach Hamburg.","en":"Tomorrow I am going to Hamburg.","ur":"کل میں ہیمبرگ جا رہا ہوں۔","kind":"positive"},{"de":"Es wird wahrscheinlich regnen.","en":"It will probably rain.","ur":"غالباً بارش ہوگی۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich werde nach Hamburg fahren morgen.","right":"Ich werde morgen nach Hamburg fahren.","why_en":"The time word goes before the infinitive at the end.","why_ur":"وقت کا لفظ آخر میں آنے والے فعل سے پہلے آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Wir ___ dich besuchen.","answer":"werden","explanation":"wir werden."},{"type":"fill_blank","prompt":"Es ___ morgen kalt. (werden)","answer":"wird","explanation":"er/sie/es wird."},{"type":"short_answer","prompt":"Say: Next week I will start the course.","answer":"Nächste Woche beginne ich den Kurs.","explanation":"Present + future time word is natural."}],"summary_en":"Express plans and predictions with werden + infinitive and the present tense.","summary_ur":"خلاصہ: مستقبل کا اظہار۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A2'
  and m.module_number = 2
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 3: Sentence Structures
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a2-m3-subordinate', 'Subordinate clauses with weil, dass and wenn', 'grammar', 'Give reasons, report thoughts and describe conditions with verb-final clauses.', $ga${"objectives":["Put the conjugated verb at the end of a subordinate clause.","Use weil, dass and wenn correctly.","Combine main and subordinate clauses."],"explanation":{"en":"After weil (because), dass (that) and wenn (when/if), the conjugated verb moves to the end: 'Ich lerne Deutsch, weil ich in Deutschland arbeiten möchte.'","ur":"اس سبق میں آپ بنیادی جملے کے ساتھ ذیلی جملے سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"main clause + conjunction + … + verb","rules":[{"title":"weil","detail_en":"Answers 'warum?': Ich bleibe zu Hause, weil ich krank bin.","detail_ur":""},{"title":"dass","detail_en":"Reports thoughts and facts: Ich glaube, dass er Recht hat.","detail_ur":""},{"title":"wenn","detail_en":"Condition or repeated time: Wenn es regnet, bleibe ich zu Hause.","detail_ur":""}],"examples":[{"de":"Ich lerne Deutsch, weil ich in Deutschland arbeiten möchte.","en":"I learn German because I want to work in Germany.","ur":"میں جرمن سیکھتا ہوں کیونکہ میں جرمنی میں کام کرنا چاہتا ہوں۔","kind":"positive"},{"de":"Ich glaube, dass du Recht hast.","en":"I think that you are right.","ur":"مجھے لگتا ہے کہ تم ٹھیک ہو۔","kind":"positive"},{"de":"Wenn ich Zeit habe, gehe ich schwimmen.","en":"If I have time, I go swimming.","ur":"اگر وقت ہو تو میں تیراکی کرنے جاتا ہوں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich lerne Deutsch, weil ich möchte in Deutschland arbeiten.","right":"Ich lerne Deutsch, weil ich in Deutschland arbeiten möchte.","why_en":"The conjugated verb goes to the end after weil.","why_ur":"weil کے بعد فعل آخر میں آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Ich bleibe zu Hause, weil ich krank ___.","answer":"bin","explanation":"verb final after weil."},{"type":"fill_blank","prompt":"Ich glaube, ___ das richtig ist.","answer":"dass","explanation":"dass introduces a reported clause."},{"type":"short_answer","prompt":"Combine: Ich habe keine Zeit. Ich komme nicht. (weil)","answer":"Ich komme nicht, weil ich keine Zeit habe.","explanation":"Verb final."}],"summary_en":"Give reasons, report thoughts and describe conditions with verb-final clauses.","summary_ur":"خلاصہ: بنیادی جملے کے ساتھ ذیلی جملے۔"}$ga$::jsonb, 12, 1, true),
    ('a2-m3-connectors', 'Connectors: deshalb, trotzdem, außerdem', 'grammar', 'Link ideas and show contrast or addition without losing verb-second order.', $ga${"objectives":["Use deshalb, trotzdem and außerdem in position one.","Keep the verb in second position after them.","Choose the right logical connection."],"explanation":{"en":"Conjunctions like deshalb (therefore), trotzdem (nevertheless) and außerdem (besides) take position one, so the verb comes immediately after them and the subject follows: 'Ich war krank, deshalb bin ich zu Hause geblieben.'","ur":"اس سبق میں آپ جملوں کو جوڑنے والے الفاظ سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"connector + verb + subject + …","rules":[{"title":"deshalb / darum","detail_en":"Shows a result: Ich habe gelernt, deshalb habe ich bestanden.","detail_ur":""},{"title":"trotzdem","detail_en":"Shows contrast: Es regnet, trotzdem gehen wir spazieren.","detail_ur":""},{"title":"außerdem","detail_en":"Adds a point: Ich spreche Englisch, außerdem lerne ich Deutsch.","detail_ur":""}],"examples":[{"de":"Es regnet, trotzdem gehen wir spazieren.","en":"It is raining; nevertheless we are going for a walk.","ur":"بارش ہو رہی ہے، پھر بھی ہم سیر پر جا رہے ہیں۔","kind":"positive"},{"de":"Ich war krank, deshalb bin ich zu Hause geblieben.","en":"I was ill, so I stayed at home.","ur":"میں بیمار تھا، اسی لیے گھر رہا۔","kind":"positive"},{"de":"Sie arbeitet viel, außerdem hat sie zwei Kinder.","en":"She works a lot; besides, she has two children.","ur":"وہ بہت کام کرتی ہے، اس کے علاوہ اس کے دو بچے ہیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Es regnet, trotzdem wir gehen spazieren.","right":"Es regnet, trotzdem gehen wir spazieren.","why_en":"After trotzdem the verb comes second.","why_ur":"trotzdem کے بعد فعل دوسری جگہ آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which connector shows a result?","answer":"deshalb","explanation":"deshalb = therefore."},{"type":"fill_blank","prompt":"Ich habe kein Geld, ___ bleibe ich zu Hause.","answer":"deshalb","explanation":"Result → deshalb."},{"type":"short_answer","prompt":"Rewrite: Ich bin müde. Ich arbeite weiter. (trotzdem)","answer":"Ich bin müde, trotzdem arbeite ich weiter.","explanation":"Verb second after trotzdem."}],"summary_en":"Link ideas and show contrast or addition without losing verb-second order.","summary_ur":"خلاصہ: جملوں کو جوڑنے والے الفاظ۔"}$ga$::jsonb, 12, 2, true),
    ('a2-m3-relative', 'Introduction to relative clauses', 'grammar', 'Give extra information about a person or thing with der, die, das.', $ga${"objectives":["Use der, die, das as relative pronouns.","Match the pronoun to the noun it describes.","Put the verb at the end of the clause."],"explanation":{"en":"A relative clause describes a noun and is introduced by a relative pronoun that matches the noun's gender and number. The verb goes to the end: 'Der Mann, der dort steht, ist mein Lehrer.'","ur":"اس سبق میں آپ رشتہ دار جملے (relative clauses) سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"noun + , + relative pronoun + … + verb","rules":[{"title":"Pronouns","detail_en":"der (m), die (f), das (n), die (pl). Their case depends on their role in the relative clause.","detail_ur":""},{"title":"Punctuation","detail_en":"A comma separates the relative clause from the main clause.","detail_ur":""},{"title":"Position","detail_en":"Relative clause directly follows the noun it describes.","detail_ur":""}],"examples":[{"de":"Der Mann, der dort steht, ist mein Lehrer.","en":"The man who is standing there is my teacher.","ur":"جو آدمی وہاں کھڑا ہے وہ میرا ٹیچر ہے۔","kind":"positive"},{"de":"Das Buch, das ich lese, ist interessant.","en":"The book that I am reading is interesting.","ur":"جو کتاب میں پڑھ رہا ہوں وہ دلچسپ ہے۔","kind":"positive"},{"de":"Die Frau, die hier arbeitet, heißt Anna.","en":"The woman who works here is called Anna.","ur":"جو عورت یہاں کام کرتی ہے اس کا نام انا ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Der Mann, der steht dort, ist mein Lehrer.","right":"Der Mann, der dort steht, ist mein Lehrer.","why_en":"The verb goes to the end of the relative clause.","why_ur":"رشتہ دار جملے میں فعل آخر میں آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Das Buch, ___ ich lese, ist gut.","answer":"das","explanation":"Buch is neuter → das."},{"type":"fill_blank","prompt":"Die Frau, ___ dort wohnt, ist Ärztin.","answer":"die","explanation":"Frau is feminine → die."},{"type":"short_answer","prompt":"Combine: Der Film ist lustig. Ich sehe den Film.","answer":"Der Film, den ich sehe, ist lustig.","explanation":"Accusative masculine pronoun: den."}],"summary_en":"Give extra information about a person or thing with der, die, das.","summary_ur":"خلاصہ: رشتہ دار جملے (relative clauses)۔"}$ga$::jsonb, 12, 3, true),
    ('a2-m3-zu', 'Infinitive with zu', 'grammar', 'Express intentions, hopes and duties with zu + infinitive.', $ga${"objectives":["Use zu + infinitive after expressions like 'Ich habe Lust …'.","Place zu correctly with separable verbs.","Use um … zu for purpose."],"explanation":{"en":"Many expressions are followed by zu + infinitive: 'Ich habe Lust, ins Kino zu gehen'. With separable verbs, zu goes between the prefix and the verb: 'Ich versuche, früher aufzustehen'.","ur":"اس سبق میں آپ zu کے ساتھ مصدر سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"expression + , + … zu + infinitive","rules":[{"title":"Common triggers","detail_en":"Ich habe Lust, Ich habe keine Zeit, Ich versuche, Es ist wichtig, Ich hoffe.","detail_ur":""},{"title":"Separable verbs","detail_en":"aufstehen → aufzustehen, einkaufen → einzukaufen, anrufen → anzurufen.","detail_ur":""},{"title":"Purpose","detail_en":"um … zu = in order to: Ich lerne Deutsch, um in Deutschland zu arbeiten.","detail_ur":""}],"examples":[{"de":"Ich habe Lust, ins Kino zu gehen.","en":"I feel like going to the cinema.","ur":"میں سنیما جانا چاہتا ہوں۔","kind":"positive"},{"de":"Es ist wichtig, jeden Tag zu üben.","en":"It is important to practise every day.","ur":"ہر روز مشق کرنا ضروری ہے۔","kind":"positive"},{"de":"Ich versuche, früher aufzustehen.","en":"I am trying to get up earlier.","ur":"میں جلدی اٹھنے کی کوشش کر رہا ہوں۔","kind":"positive"},{"de":"Ich lerne Deutsch, um in Deutschland zu arbeiten.","en":"I am learning German in order to work in Germany.","ur":"میں جرمنی میں کام کرنے کے لیے جرمن سیکھ رہا ہوں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich versuche aufzustehen früher.","right":"Ich versuche, früher aufzustehen.","why_en":"zu stays with the infinitive at the end.","why_ur":"zu مصدر کے ساتھ آخر میں آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Ich habe Lust, schwimmen ___.","answer":"zu gehen","explanation":"Lust haben + zu + infinitive."},{"type":"fill_blank","prompt":"Ich versuche, früher ___. (aufstehen)","answer":"aufzustehen","explanation":"Separable: auf + zu + stehen."},{"type":"short_answer","prompt":"Translate: It is important to learn vocabulary.","answer":"Es ist wichtig, Vokabeln zu lernen.","explanation":"Es ist wichtig + zu + infinitive."}],"summary_en":"Express intentions, hopes and duties with zu + infinitive.","summary_ur":"خلاصہ: zu کے ساتھ مصدر۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A2'
  and m.module_number = 3
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 4: Advanced Everyday Grammar
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a2-m4-comparison', 'Comparative and superlative', 'grammar', 'Compare people and things and express the highest degree.', $ga${"objectives":["Form comparatives with -er and superlatives with am -sten.","Use als and wie correctly.","Recognise irregular forms."],"explanation":{"en":"Add -er for the comparative and 'am …-sten' for the superlative: schnell → schneller → am schnellsten. Use 'als' after a comparative and 'wie' for equality.","ur":"اس سبق میں آپ تقابلی اور اعلیٰ درجہ سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"adjective + -er + als · am + adjective + -sten","rules":[{"title":"Regular","detail_en":"billig → billiger → am billigsten, schön → schöner → am schönsten.","detail_ur":""},{"title":"Irregular","detail_en":"gut → besser → am besten, viel → mehr → am meisten, gern → lieber → am liebsten, hoch → höher → am höchsten.","detail_ur":""},{"title":"als vs wie","detail_en":"Berlin ist größer als Bonn. Bonn ist nicht so groß wie Berlin.","detail_ur":""}],"examples":[{"de":"Der Zug ist schneller als der Bus.","en":"The train is faster than the bus.","ur":"ٹرین بس سے تیز ہے۔","kind":"positive"},{"de":"Das ist das beste Restaurant in der Stadt.","en":"That is the best restaurant in the city.","ur":"یہ شہر کا بہترین ریستوران ہے۔","kind":"positive"},{"de":"Ich trinke lieber Tee als Kaffee.","en":"I prefer tea to coffee.","ur":"مجھے کافی سے زیادہ چائے پسند ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Berlin ist größer wie Bonn.","right":"Berlin ist größer als Bonn.","why_en":"Use als after a comparative.","why_ur":"تقابلی درجے کے بعد als آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"What is the comparative of 'gut'?","answer":"besser","explanation":"Irregular: gut → besser."},{"type":"fill_blank","prompt":"Mein Bruder ist ___ als ich. (alt)","answer":"älter","explanation":"alt → älter."},{"type":"short_answer","prompt":"Translate: This book is as interesting as that one.","answer":"Dieses Buch ist so interessant wie das.","explanation":"Equality: so … wie."}],"summary_en":"Compare people and things and express the highest degree.","summary_ur":"خلاصہ: تقابلی اور اعلیٰ درجہ۔"}$ga$::jsonb, 12, 1, true),
    ('a2-m4-adjectives', 'Adjective endings', 'grammar', 'Put the right ending on adjectives before a noun.', $ga${"objectives":["Use -e and -en in the most common patterns.","Understand the role of the article.","Apply endings in the nominative and accusative."],"explanation":{"en":"An adjective before a noun needs an ending. With der/die/das: nominative -e for all genders, accusative masculine -en, others -e. With ein/eine: masculine/neuter nominative -er/-es, feminine -e.","ur":"اس سبق میں آپ اسم سے پہلے صفت کی گردان سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"article + adjective + ending + noun","rules":[{"title":"With definite article","detail_en":"der gute Wein, die gute Suppe, das gute Brot; den guten Wein, die gute Suppe, das gute Brot.","detail_ur":""},{"title":"With ein","detail_en":"ein guter Wein, eine gute Suppe, ein gutes Brot; einen guten Wein.","detail_ur":""},{"title":"Plural","detail_en":"die guten Weine; gute Weine (without article).","detail_ur":""}],"examples":[{"de":"Das ist ein guter Plan.","en":"That is a good plan.","ur":"یہ ایک اچھا منصوبہ ہے۔","kind":"positive"},{"de":"Ich trinke den kalten Kaffee.","en":"I am drinking the cold coffee.","ur":"میں ٹھنڈی کافی پی رہا ہوں۔","kind":"positive"},{"de":"Wir haben eine kleine Wohnung.","en":"We have a small flat.","ur":"ہمارے پاس ایک چھوٹا اپارٹمنٹ ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Das ist ein gute Plan.","right":"Das ist ein guter Plan.","why_en":"Masculine nominative after ein takes -er.","why_ur":"ein کے بعد مذکر میں -er لگتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Ich habe ein ___ Auto. (neu)","answer":"neues","explanation":"Neuter nominative after ein → -es."},{"type":"fill_blank","prompt":"Der ___ Film war toll. (neu)","answer":"neue","explanation":"Definite masculine nominative → -e."},{"type":"short_answer","prompt":"Complete: Ich sehe den ___ Mann. (alt)","answer":"alten","explanation":"Accusative masculine definite → -en."}],"summary_en":"Put the right ending on adjectives before a noun.","summary_ur":"خلاصہ: اسم سے پہلے صفت کی گردان۔"}$ga$::jsonb, 12, 2, true),
    ('a2-m4-imperative', 'The imperative', 'grammar', 'Give instructions, advice and requests in the du, ihr and Sie forms.', $ga${"objectives":["Form the du, ihr and Sie imperative.","Use the right tone in different situations.","Add bitte or mal to soften requests."],"explanation":{"en":"The imperative changes with the person you address. For du, drop the -st ending: 'Komm!' For Sie, use the infinitive + Sie: 'Kommen Sie!'. Add bitte to be polite.","ur":"اس سبق میں آپ حکم یا درخواست کا صیغہ سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"verb stem (+ e) · verb + ihr · verb + Sie","rules":[{"title":"du","detail_en":"Komm her! Warte mal! Öffne die Tür! (verbs in -t/-d add -e)","detail_ur":""},{"title":"ihr","detail_en":"Kommt her! Wartet mal! Öffnet die Tür!","detail_ur":""},{"title":"Sie","detail_en":"Kommen Sie her! Warten Sie mal! Öffnen Sie die Tür!","detail_ur":""},{"title":"Separable","detail_en":"Steh auf! / Steht auf! / Stehen Sie auf!","detail_ur":""}],"examples":[{"de":"Komm bitte herein!","en":"Please come in! (du)","ur":"براہِ کرم اندر آئیں!","kind":"positive"},{"de":"Warten Sie bitte einen Moment.","en":"Please wait a moment. (formal)","ur":"براہِ کرم ایک لمحہ انتظار کریں۔","kind":"positive"},{"de":"Macht bitte die Bücher auf.","en":"Please open your books. (ihr)","ur":"براہِ کرم کتابیں کھولیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Kommen du hier!","right":"Komm hier!","why_en":"du imperative drops the ending and the pronoun.","why_ur":"du کے ساتھ ضمیر نہیں آتی۔"}],"exercises":[{"type":"multiple_choice","prompt":"Formal imperative of 'warten':","answer":"Warten Sie","explanation":"Sie imperative = infinitive + Sie."},{"type":"fill_blank","prompt":"___ bitte langsam! (sprechen, du)","answer":"Sprich","explanation":"sprechen → sprich (vowel change)."},{"type":"short_answer","prompt":"Say: Open the window, please. (du)","answer":"Öffne bitte das Fenster.","explanation":"du imperative."}],"summary_en":"Give instructions, advice and requests in the du, ihr and Sie forms.","summary_ur":"خلاصہ: حکم یا درخواست کا صیغہ۔"}$ga$::jsonb, 12, 3, true),
    ('a2-m4-prepositions', 'Prepositions and cases', 'grammar', 'Choose the right preposition and case for time and place.', $ga${"objectives":["Group prepositions by case.","Use time prepositions correctly.","Avoid common case mistakes."],"explanation":{"en":"Prepositions control the case: mit, nach, bei, seit, von, zu, aus take dative; durch, für, gegen, ohne, um take accusative. Two-way prepositions depend on movement or position.","ur":"اس سبق میں آپ حروفِ جار اور کیس سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"preposition + correct case","rules":[{"title":"Dative","detail_en":"mit dem Auto, nach dem Essen, seit einem Jahr, zu Hause, aus der Schweiz.","detail_ur":""},{"title":"Accusative","detail_en":"für den Kurs, durch den Park, ohne mich, gegen die Wand, um die Ecke.","detail_ur":""},{"title":"Time","detail_en":"am Montag, im Januar, um sieben Uhr, seit 2020, vor dem Essen, nach der Arbeit.","detail_ur":""}],"examples":[{"de":"Ich fahre mit dem Fahrrad.","en":"I go by bicycle.","ur":"میں سائیکل سے جاتا ہوں۔","kind":"positive"},{"de":"Das Geschenk ist für meinen Bruder.","en":"The present is for my brother.","ur":"تحفہ میرے بھائی کے لیے ہے۔","kind":"positive"},{"de":"Seit einem Jahr lerne ich Deutsch.","en":"I have been learning German for a year.","ur":"میں ایک سال سے جرمن سیکھ رہا ہوں۔","kind":"positive"},{"de":"Wir treffen uns um sieben Uhr.","en":"We meet at seven o'clock.","ur":"ہم سات بجے ملتے ہیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich fahre mit der Fahrrad.","right":"Ich fahre mit dem Fahrrad.","why_en":"Fahrrad is neuter; mit takes the dative → dem.","why_ur":"Fahrrad نپنس ہے، داتیو میں dem۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Das ist für ___ Frau. (die)","answer":"die","explanation":"für + accusative; feminine stays die."},{"type":"fill_blank","prompt":"Ich wohne seit ___ Jahr in Berlin. (ein)","answer":"einem","explanation":"seit + dative; neuter → einem."},{"type":"short_answer","prompt":"Translate: without me","answer":"ohne mich","explanation":"ohne + accusative."}],"summary_en":"Choose the right preposition and case for time and place.","summary_ur":"خلاصہ: حروفِ جار اور کیس۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A2'
  and m.module_number = 4
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 5: A2 Vocabulary
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a2-m5-education', 'Education and learning', 'vocabulary', 'Talk about courses, exams and learning goals.', $ga${"objectives":["Name types of schools and courses.","Talk about exams and certificates.","Describe your learning goals."],"explanation":{"en":"Education vocabulary appears in everyday life and in exams. Learn words in phrases: einen Kurs besuchen, eine Prüfung machen, das Zertifikat bekommen.","ur":"اس سبق میں آپ تعلیم اور سیکھنے سے متعلق الفاظ سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"einen Kurs besuchen · eine Prüfung machen","rules":[{"title":"Places","detail_en":"die Schule, die Universität, die Volkshochschule, der Kurs, der Unterricht.","detail_ur":""},{"title":"People","detail_en":"der Lehrer, die Lehrerin, der Student, die Studentin, der Teilnehmer.","detail_ur":""},{"title":"Actions","detail_en":"lernen, üben, wiederholen, bestehen, durchfallen, sich anmelden.","detail_ur":""}],"examples":[{"de":"Ich besuche einen Deutschkurs an der Volkshochschule.","en":"I attend a German course at the adult education centre.","ur":"میں ایڈلٹ ایجوکیشن سینٹر میں جرمن کورس کر رہا ہوں۔","kind":"positive"},{"de":"Die Prüfung war schwieriger als erwartet.","en":"The exam was harder than expected.","ur":"امتحان توقع سے مشکل تھا۔","kind":"positive"},{"de":"Ich möchte das A2-Zertifikat bekommen.","en":"I would like to get the A2 certificate.","ur":"میں A2 سرٹیفکیٹ حاصل کرنا چاہتا ہوں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich mache einen Kurs.","right":"Ich besuche einen Kurs.","why_en":"Courses are 'besucht', exams are 'gemacht'.","why_ur":"کورس 'besuchen' سے اور امتحان 'machen' سے ہوتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which word means 'exam'?","answer":"die Prüfung","explanation":"Prüfung = exam."},{"type":"fill_blank","prompt":"Ich möchte mich für den Kurs ___. (register)","answer":"anmelden","explanation":"sich anmelden = to register."},{"type":"short_answer","prompt":"Say: I passed the exam.","answer":"Ich habe die Prüfung bestanden.","explanation":"bestehen → bestanden."}],"summary_en":"Talk about courses, exams and learning goals.","summary_ur":"خلاصہ: تعلیم اور سیکھنے سے متعلق الفاظ۔"}$ga$::jsonb, 12, 1, true),
    ('a2-m5-work', 'Work and careers', 'vocabulary', 'Describe jobs, working hours and simple career plans.', $ga${"objectives":["Name common jobs and workplaces.","Talk about working hours and conditions.","Describe a job application."],"explanation":{"en":"Work vocabulary is useful for the workplace and for exam role-plays. Learn the difference between 'die Arbeit' (work), 'der Beruf' (profession) and 'die Stelle' (position).","ur":"اس سبق میں آپ کام اور پیشے سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Ich arbeite als … · Ich suche eine Stelle als …","rules":[{"title":"Jobs","detail_en":"der Arzt / die Ärztin, der Verkäufer, der Ingenieur, der Kellner, die Sekretärin, der Lehrer.","detail_ur":""},{"title":"Conditions","detail_en":"die Arbeitszeit, der Vertrag, das Gehalt, die Kollegen, der Chef, die Chefin.","detail_ur":""},{"title":"Applications","detail_en":"sich bewerben um, der Lebenslauf, das Bewerbungsschreiben, das Vorstellungsgespräch.","detail_ur":""}],"examples":[{"de":"Ich arbeite als Krankenpfleger in einem Krankenhaus.","en":"I work as a nurse in a hospital.","ur":"میں ہسپتال میں نرس کے طور پر کام کرتا ہوں۔","kind":"positive"},{"de":"Die Arbeitszeit ist von acht bis sechzehn Uhr.","en":"Working hours are from eight to four.","ur":"کام کا وقت آٹھ سے چار بجے تک ہے۔","kind":"positive"},{"de":"Ich möchte mich um diese Stelle bewerben.","en":"I would like to apply for this position.","ur":"میں اس آسامی کے لیے درخواست دینا چاہتا ہوں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich bewerbe diese Stelle.","right":"Ich bewerbe mich um diese Stelle.","why_en":"sich bewerben um = to apply for.","why_ur":"درخواست دینے کے لیے 'sich bewerben um' آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"What is 'das Gehalt'?","answer":"salary","explanation":"Gehalt = salary."},{"type":"fill_blank","prompt":"Ich arbeite ___ Verkäufer.","answer":"als","explanation":"arbeiten als + profession."},{"type":"short_answer","prompt":"Say: I am looking for a part-time job.","answer":"Ich suche eine Teilzeitstelle.","explanation":"Teilzeit = part-time."}],"summary_en":"Describe jobs, working hours and simple career plans.","summary_ur":"خلاصہ: کام اور پیشے۔"}$ga$::jsonb, 12, 2, true),
    ('a2-m5-travel', 'Travel and holidays', 'vocabulary', 'Book accommodation, describe trips and deal with travel problems.', $ga${"objectives":["Name accommodation and transport.","Talk about a trip in the past.","Report a simple travel problem."],"explanation":{"en":"Travel vocabulary combines transport, accommodation and past narration. Use the Perfekt to report what happened: 'Ich habe den Zug verpasst'.","ur":"اس سبق میں آپ سفر اور چھٹیاں سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Ich habe … gebucht / verpasst / besucht","rules":[{"title":"Transport","detail_en":"der Zug, der Bus, das Flugzeug, der Bahnhof, der Flughafen, die Fahrkarte, der Anschluss.","detail_ur":""},{"title":"Accommodation","detail_en":"das Hotel, die Pension, die Ferienwohnung, das Zimmer, die Rezeption, die Buchung.","detail_ur":""},{"title":"Problems","detail_en":"Ich habe den Zug verpasst. Mein Koffer ist nicht angekommen. Das Hotel war voll.","detail_ur":""}],"examples":[{"de":"Wir haben eine Ferienwohnung in Italien gebucht.","en":"We booked a holiday flat in Italy.","ur":"ہم نے اٹلی میں چھٹیوں کا اپارٹمنٹ بک کیا۔","kind":"positive"},{"de":"Der Zug hatte zwanzig Minuten Verspätung.","en":"The train was twenty minutes late.","ur":"ٹرین بیس منٹ تاخیر سے تھی۔","kind":"positive"},{"de":"Ich habe meinen Koffer am Flughafen verloren.","en":"I lost my suitcase at the airport.","ur":"میں نے اپنا سوٹ کیس ہوائی اڈے پر کھو دیا۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe den Zug verpasst gehabt.","right":"Ich habe den Zug verpasst.","why_en":"The Perfekt needs only one helping verb.","why_ur":"Perfekt میں ایک ہی معاون فعل آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"What is 'die Verspätung'?","answer":"delay","explanation":"Verspätung = delay."},{"type":"fill_blank","prompt":"Ich möchte ein Zimmer ___. (book)","answer":"buchen","explanation":"buchen = to book."},{"type":"short_answer","prompt":"Say: I missed the bus.","answer":"Ich habe den Bus verpasst.","explanation":"verpassen → verpasst."}],"summary_en":"Book accommodation, describe trips and deal with travel problems.","summary_ur":"خلاصہ: سفر اور چھٹیاں۔"}$ga$::jsonb, 12, 3, true),
    ('a2-m5-health', 'Health, housing and technology', 'vocabulary', 'Handle health appointments, describe your home and use everyday technology words.', $ga${"objectives":["Describe symptoms and make a doctor's appointment.","Describe rooms, rent and housing problems.","Use common technology and internet words."],"explanation":{"en":"These three areas appear together in A2 exams. Learn useful chunks: 'Ich habe Kopfschmerzen', 'Die Miete ist hoch', 'Das Internet funktioniert nicht'.","ur":"اس سبق میں آپ صحت، رہائش اور ٹیکنالوجی سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Ich habe …schmerzen · Die Miete ist … · … funktioniert nicht","rules":[{"title":"Health","detail_en":"die Kopfschmerzen, das Fieber, der Husten, die Erkältung, die Tablette, das Rezept, der Termin.","detail_ur":""},{"title":"Housing","detail_en":"die Miete, die Nebenkosten, der Vermieter, die Wohnung, der Balkon, die Heizung, der Umzug.","detail_ur":""},{"title":"Technology","detail_en":"das Handy, der Laptop, das WLAN, das Passwort, der Bildschirm, die App, funktionieren.","detail_ur":""}],"examples":[{"de":"Ich habe seit gestern Kopfschmerzen.","en":"I have had a headache since yesterday.","ur":"مجھے کل سے سر درد ہے۔","kind":"positive"},{"de":"Die Miete ist zu hoch für mich.","en":"The rent is too high for me.","ur":"میرے لیے کرایہ بہت زیادہ ہے۔","kind":"positive"},{"de":"Das WLAN funktioniert nicht. Kannst du mir helfen?","en":"The Wi-Fi is not working. Can you help me?","ur":"وائی فائی کام نہیں کر رہا۔ کیا آپ مدد کر سکتے ہیں؟","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe Kopfschmerz.","right":"Ich habe Kopfschmerzen.","why_en":"Use the plural for this common symptom.","why_ur":"عام طور پر Kopfschmerzen جمع میں آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which word means 'rent'?","answer":"die Miete","explanation":"Miete = rent."},{"type":"fill_blank","prompt":"Die Heizung ___ nicht. (work)","answer":"funktioniert","explanation":"funktionieren = to work/function."},{"type":"short_answer","prompt":"Say: I need a doctor's appointment.","answer":"Ich brauche einen Termin beim Arzt.","explanation":"Termin beim Arzt = doctor's appointment."}],"summary_en":"Handle health appointments, describe your home and use everyday technology words.","summary_ur":"خلاصہ: صحت، رہائش اور ٹیکنالوجی۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A2'
  and m.module_number = 5
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 6: Communication Skills
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a2-m6-experiences', 'Talking about experiences', 'communication', 'Tell a short story about a past experience and react to someone else''s story.', $ga${"objectives":["Structure a story with time connectors.","Use the Perfekt consistently.","React with 'Das klingt …' and follow-up questions."],"explanation":{"en":"A good A2 story has a setting, two or three events and a reaction. Use zuerst, dann, danach, am Ende. Keep the Perfekt for the events.","ur":"اس سبق میں آپ ماضی کے تجربات بیان کرنا سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"zuerst … dann … danach … am Ende","rules":[{"title":"Opening","detail_en":"Letztes Jahr bin ich … gefahren. / Am Wochenende habe ich …","detail_ur":""},{"title":"Events","detail_en":"Zuerst habe ich …, dann sind wir …, danach habe ich …","detail_ur":""},{"title":"Reactions","detail_en":"Das klingt toll! Wie war das? Das hätte ich nicht gedacht.","detail_ur":""}],"examples":[{"de":"Letzten Sommer bin ich nach Österreich gefahren.","en":"Last summer I went to Austria.","ur":"پچھلی گرمیوں میں میں آسٹریا گیا۔","kind":"positive"},{"de":"Zuerst haben wir die Altstadt besucht, danach sind wir wandern gegangen.","en":"First we visited the old town, then we went hiking.","ur":"پہلے ہم پرانے شہر گئے، پھر ہم پیدل سیر پر گئے۔","kind":"positive"},{"de":"Am Ende war ich sehr müde, aber glücklich.","en":"In the end I was very tired but happy.","ur":"آخر میں میں بہت تھکا مگر خوش تھا۔","kind":"positive"}],"common_mistakes":[{"wrong":"Zuerst ich habe gefrühstückt.","right":"Zuerst habe ich gefrühstückt.","why_en":"After a fronted time word, the verb comes second.","why_ur":"پہلے وقت کے لفظ کے بعد فعل دوسری جگہ آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which connector shows the end of a story?","answer":"am Ende","explanation":"am Ende = in the end."},{"type":"fill_blank","prompt":"___ habe ich die Tickets gekauft. (first)","answer":"Zuerst","explanation":"Zuerst = first."},{"type":"short_answer","prompt":"Tell one sentence about last weekend in the Perfekt.","answer":"Am Wochenende habe ich …","explanation":"Use haben/sein + participle."}],"summary_en":"Tell a short story about a past experience and react to someone else's story.","summary_ur":"خلاصہ: ماضی کے تجربات بیان کرنا۔"}$ga$::jsonb, 12, 1, true),
    ('a2-m6-plans', 'Plans and invitations', 'communication', 'Invite someone, make arrangements and react to a change of plan.', $ga${"objectives":["Invite someone with a concrete suggestion.","Negotiate a time and place.","React politely when plans change."],"explanation":{"en":"A2 invitations are concrete: 'Hast du Lust, am Samstag ins Kino zu gehen?'. Suggest alternatives with 'Wie wäre es mit …?' and react flexibly.","ur":"اس سبق میں آپ منصوبے اور دعوتیں سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Hast du Lust, … zu …? · Wie wäre es mit …?","rules":[{"title":"Inviting","detail_en":"Hast du Lust, …? / Ich möchte dich einladen. / Kommst du mit?","detail_ur":""},{"title":"Suggesting","detail_en":"Wie wäre es am Freitag um sieben? / Wir könnten uns im Café treffen.","detail_ur":""},{"title":"Changing","detail_en":"Das passt leider nicht. Können wir es verschieben? Mir ist etwas dazwischengekommen.","detail_ur":""}],"examples":[{"de":"Hast du Lust, am Samstag ins Kino zu gehen?","en":"Do you feel like going to the cinema on Saturday?","ur":"کیا تم ہفتے کو سنیما جانا چاہو گے؟","kind":"positive"},{"de":"Wie wäre es mit einem Kaffee am Nachmittag?","en":"How about a coffee in the afternoon?","ur":"دوپہر میں کافی کیسا رہے گا؟","kind":"positive"},{"de":"Mir ist etwas dazwischengekommen. Können wir es verschieben?","en":"Something came up. Can we postpone it?","ur":"کچھ درمیان میں آ گیا۔ کیا ہم اسے مؤخر کر سکتے ہیں؟","kind":"positive"}],"common_mistakes":[{"wrong":"Hast du Lust ins Kino gehen?","right":"Hast du Lust, ins Kino zu gehen?","why_en":"Lust haben needs zu + infinitive.","why_ur":"Lust haben کے بعد zu + مصدر آتا ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which phrase suggests an alternative?","answer":"Wie wäre es mit …?","explanation":"Wie wäre es mit = how about."},{"type":"fill_blank","prompt":"Hast du Lust, ins Kino ___.","answer":"zu gehen","explanation":"zu + infinitive."},{"type":"short_answer","prompt":"Postpone politely: Can we move it to Sunday?","answer":"Können wir es auf Sonntag verschieben?","explanation":"verschieben = to postpone."}],"summary_en":"Invite someone, make arrangements and react to a change of plan.","summary_ur":"خلاصہ: منصوبے اور دعوتیں۔"}$ga$::jsonb, 12, 2, true),
    ('a2-m6-doctor', 'At the doctor''s', 'communication', 'Describe symptoms, answer questions and understand medical advice.', $ga${"objectives":["Describe what hurts and for how long.","Answer questions about allergies and medication.","Understand instructions for taking medicine."],"explanation":{"en":"At the doctor's, be specific: where it hurts, since when and how strong. Use 'Es tut weh' for pain and 'Ich bin allergisch gegen …' for allergies.","ur":"اس سبق میں آپ ڈاکٹر کے پاس سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Ich habe … seit … · Es tut weh.","rules":[{"title":"Symptoms","detail_en":"Ich habe Halsschmerzen. Mir ist schlecht. Ich fühle mich schwach. Es tut hier weh.","detail_ur":""},{"title":"Questions","detail_en":"Seit wann haben Sie das? Haben Sie Fieber? Sind Sie allergisch gegen etwas?","detail_ur":""},{"title":"Advice","detail_en":"Nehmen Sie die Tabletten zweimal täglich. Bleiben Sie im Bett. Kommen Sie in drei Tagen wieder.","detail_ur":""}],"examples":[{"de":"Mir ist schlecht und ich habe Fieber.","en":"I feel sick and I have a fever.","ur":"میں بیمار محسوس کر رہا ہوں اور مجھے بخار ہے۔","kind":"positive"},{"de":"Es tut hier weh, besonders beim Schlucken.","en":"It hurts here, especially when swallowing.","ur":"یہاں درد ہے، خاص طور پر نگلتے وقت۔","kind":"positive"},{"de":"Nehmen Sie die Tablette nach dem Essen.","en":"Take the tablet after the meal.","ur":"کھانے کے بعد گولی لیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich bin schlecht.","right":"Mir ist schlecht.","why_en":"Use the dative 'mir ist schlecht' for nausea.","why_ur":"متلی کے لیے 'mir ist schlecht' کہتے ہیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"The doctor asks 'Seit wann?' What do you answer?","answer":"Seit drei Tagen.","explanation":"Seit + duration."},{"type":"fill_blank","prompt":"Ich bin allergisch ___ Penicillin.","answer":"gegen","explanation":"allergisch gegen + accusative."},{"type":"short_answer","prompt":"Say: I have a sore throat.","answer":"Ich habe Halsschmerzen.","explanation":"Halsschmerzen = sore throat."}],"summary_en":"Describe symptoms, answer questions and understand medical advice.","summary_ur":"خلاصہ: ڈاکٹر کے پاس۔"}$ga$::jsonb, 12, 3, true),
    ('a2-m6-emails', 'Formal emails and phone calls', 'communication', 'Write a formal email or make a call about housing, work or an appointment.', $ga${"objectives":["Use a formal greeting and closing.","State your request clearly.","Ask for confirmation and provide contact details."],"explanation":{"en":"Formal German uses Sie, a clear subject line and a polite request. End with 'Mit freundlichen Grüßen'. On the phone, say who you are and why you are calling.","ur":"اس سبق میں آپ رسمی ای میل اور فون کال سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"Betreff: … · Sehr geehrte … · Mit freundlichen Grüßen","rules":[{"title":"Opening","detail_en":"Sehr geehrte Frau Weber, / Sehr geehrter Herr Klein,","detail_ur":""},{"title":"Request","detail_en":"Ich schreibe Ihnen wegen … / Ich möchte gerne wissen, ob … / Könnten Sie mir bitte …?","detail_ur":""},{"title":"Closing","detail_en":"Vielen Dank im Voraus. Mit freundlichen Grüßen, Ali Khan","detail_ur":""}],"examples":[{"de":"Sehr geehrte Frau Weber, ich interessiere mich für die Wohnung.","en":"Dear Ms Weber, I am interested in the flat.","ur":"محترمہ ویبر، مجھے اس اپارٹمنٹ میں دلچسپی ہے۔","kind":"positive"},{"de":"Könnten Sie mir bitte die Miete und die Nebenkosten mitteilen?","en":"Could you please tell me the rent and additional costs?","ur":"کیا آپ مجھے کرایہ اور اضافی اخراجات بتا سکتی ہیں؟","kind":"positive"},{"de":"Vielen Dank im Voraus. Mit freundlichen Grüßen, Ali Khan","en":"Thank you in advance. Kind regards, Ali Khan","ur":"پیشگی شکریہ۔ نیک تمناؤں کے ساتھ، علی خان","kind":"positive"}],"common_mistakes":[{"wrong":"Hallo Frau Weber, ich will die Wohnung.","right":"Sehr geehrte Frau Weber, ich interessiere mich für die Wohnung.","why_en":"Formal emails avoid 'wollen' and use a polite request.","why_ur":"رسمی ای میل میں شائستہ الفاظ استعمال کریں۔"}],"exercises":[{"type":"multiple_choice","prompt":"Which closing is formal?","answer":"Mit freundlichen Grüßen","explanation":"This is the standard formal closing."},{"type":"fill_blank","prompt":"___ geehrte Frau Weber,","answer":"Sehr","explanation":"Sehr geehrte …"},{"type":"short_answer","prompt":"Ask politely for information about the course.","answer":"Könnten Sie mir bitte Informationen über den Kurs schicken?","explanation":"Könnten Sie … is polite."}],"summary_en":"Write a formal email or make a call about housing, work or an appointment.","summary_ur":"خلاصہ: رسمی ای میل اور فون کال۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A2'
  and m.module_number = 6
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- Module 7: A2 Examination Preparation
insert into public.lessons
  (module_id, slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
select m.id, v.slug, v.title, v.lesson_type, v.summary, v.content::jsonb,
       v.estimated_minutes, v.sort_order, v.is_published
from public.modules m
cross join (values
    ('a2-m7-grammar-test', 'Grammar and vocabulary test', 'assessment', 'Practise typical A2 grammar and vocabulary exam tasks.', $ga${"objectives":["Complete gaps with the correct form.","Choose the right word or preposition.","Manage time across mixed tasks."],"explanation":{"en":"A2 grammar tasks test cases, tenses, connectors and prepositions in short contexts. Read the whole sentence before choosing an answer, and check the verb ending.","ur":"اس سبق میں آپ گرامر اور الفاظ کا امتحانی مشق سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"context → form → check","rules":[{"title":"Typical tasks","detail_en":"Fill in the correct article, verb form, preposition or connector.","detail_ur":""},{"title":"Tenses","detail_en":"Decide between present, Perfekt and Präteritum from time words.","detail_ur":""},{"title":"Checking","detail_en":"Re-read the sentence: does the verb agree with the subject? Is the case correct?","detail_ur":""}],"examples":[{"de":"Ich habe gestern einen Freund getroffen.","en":"I met a friend yesterday.","ur":"میں کل ایک دوست سے ملا۔","kind":"positive"},{"de":"Wenn ich Zeit habe, gehe ich ins Fitnessstudio.","en":"When I have time, I go to the gym.","ur":"جب وقت ہوتا ہے تو میں جم جاتا ہوں۔","kind":"positive"},{"de":"Sie fährt mit dem Fahrrad zur Arbeit.","en":"She cycles to work.","ur":"وہ سائیکل سے کام جاتی ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"Ich habe gestern einen Freund getroffen gehabt.","right":"Ich habe gestern einen Freund getroffen.","why_en":"One helping verb is enough.","why_ur":"ایک ہی معاون فعل کافی ہے۔"}],"exercises":[{"type":"multiple_choice","prompt":"Complete: Ich interessiere mich ___ Musik.","answer":"für","explanation":"sich interessieren für + accusative."},{"type":"fill_blank","prompt":"Er ___ gestern zu Hause geblieben. (sein)","answer":"ist","explanation":"bleiben takes sein in the Perfekt."},{"type":"short_answer","prompt":"Complete: Ich lerne Deutsch, ___ ich in Berlin arbeiten will.","answer":"weil","explanation":"Reason → weil with verb final."}],"summary_en":"Practise typical A2 grammar and vocabulary exam tasks.","summary_ur":"خلاصہ: گرامر اور الفاظ کا امتحانی مشق۔"}$ga$::jsonb, 12, 1, true),
    ('a2-m7-reading-listening', 'Reading and listening under time pressure', 'practice', 'Apply skimming, scanning and prediction strategies to A2 texts and audio.', $ga${"objectives":["Skim a text for the main idea.","Scan for specific details.","Predict answers before listening."],"explanation":{"en":"A2 texts are longer but still structured. Read the questions first, underline key words and find the matching paragraph. In listening, the answer often comes after a small pause or a repeated word.","ur":"اس سبق میں آپ وقت کی قید میں پڑھنا اور سننا سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"question → key words → evidence","rules":[{"title":"True/false tasks","detail_en":"Look for the exact detail. A text can mention a word but say the opposite.","detail_ur":""},{"title":"Matching tasks","detail_en":"Match meaning, not just one shared word.","detail_ur":""},{"title":"Listening","detail_en":"Do not stop at an unknown word; keep listening for the answer.","detail_ur":""}],"examples":[{"de":"Die Anmeldung ist bis Freitag möglich.","en":"Registration is possible until Friday.","ur":"رجسٹریشن جمعے تک ممکن ہے۔","kind":"positive"},{"de":"Der Kurs findet zweimal pro Woche statt.","en":"The course takes place twice a week.","ur":"کورس ہفتے میں دو بار ہوتا ہے۔","kind":"positive"},{"de":"Leider ist der Aufzug kaputt.","en":"Unfortunately the lift is broken.","ur":"بدقسمتی سے لفٹ خراب ہے۔","kind":"positive"}],"common_mistakes":[{"wrong":"A word appears in the text, so the answer must be true.","right":"Check what the sentence actually says about that word.","why_en":"Shared vocabulary is not proof; read the full statement.","why_ur":"مشترک لفظ ثبوت نہیں؛ پورا جملہ پڑھیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"What should you read first in a reading task?","answer":"The questions","explanation":"Questions guide your reading."},{"type":"fill_blank","prompt":"A text says 'Der Kurs ist ausgebucht'. Is there a place?","answer":"No","explanation":"ausgebucht = fully booked."},{"type":"short_answer","prompt":"Name one listening strategy.","answer":"Predict answers / listen for key words.","explanation":"Both are effective."}],"summary_en":"Apply skimming, scanning and prediction strategies to A2 texts and audio.","summary_ur":"خلاصہ: وقت کی قید میں پڑھنا اور سننا۔"}$ga$::jsonb, 12, 2, true),
    ('a2-m7-writing', 'Writing an exam message', 'practice', 'Write a complete A2 message that covers all required points.', $ga${"objectives":["Cover every bullet point in the task.","Use appropriate formal or informal language.","Check grammar and spelling before submitting."],"explanation":{"en":"In an A2 writing task, every bullet point must appear. Plan for one or two sentences per point, use connectors, and reserve two minutes to check verb endings and capital letters.","ur":"اس سبق میں آپ امتحانی پیغام لکھنا سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"greeting + point 1 + point 2 + point 3 + closing","rules":[{"title":"Planning","detail_en":"Underline the three or four content points. Number them in your plan.","detail_ur":""},{"title":"Language","detail_en":"Use weil, deshalb, trotzdem and time connectors to link sentences.","detail_ur":""},{"title":"Checking","detail_en":"Check: verb second, verb final after weil, capitalised nouns, correct greeting.","detail_ur":""}],"examples":[{"de":"Ich schreibe Ihnen, weil ich einen Termin brauche.","en":"I am writing because I need an appointment.","ur":"میں لکھ رہا ہوں کیونکہ مجھے ملاقات چاہیے۔","kind":"positive"},{"de":"Außerdem möchte ich wissen, wie lange der Kurs dauert.","en":"I would also like to know how long the course lasts.","ur":"میں یہ بھی جاننا چاہتا ہوں کہ کورس کتنا لمبا ہے۔","kind":"positive"},{"de":"Bitte antworten Sie mir bis Freitag.","en":"Please reply to me by Friday.","ur":"براہِ کرم جمعے تک جواب دیں۔","kind":"positive"}],"common_mistakes":[{"wrong":"I will write one sentence for all points.","right":"Write one or two sentences per content point.","why_en":"Examiners award points for each covered content point.","why_ur":"ہر نکات کے لیے الگ جملہ لکھیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"What happens if you miss a bullet point?","answer":"You lose content marks.","explanation":"Content points are marked separately."},{"type":"fill_blank","prompt":"Link a reason with ___.","answer":"weil","explanation":"weil gives a reason."},{"type":"short_answer","prompt":"Name one thing to check before submitting.","answer":"Verb endings / capital letters / all points covered.","explanation":"Any of these checks."}],"summary_en":"Write a complete A2 message that covers all required points.","summary_ur":"خلاصہ: امتحانی پیغام لکھنا۔"}$ga$::jsonb, 12, 3, true),
    ('a2-m7-speaking-mock', 'Speaking and the A2 mock exam', 'assessment', 'Practise the speaking tasks and complete a full mock exam.', $ga${"objectives":["Introduce yourself and ask questions.","Describe a picture or a topic.","Plan and complete a mock exam."],"explanation":{"en":"The A2 speaking exam usually includes introductions, questions about a topic and planning something together. Speak in full sentences, ask a question back and use polite forms.","ur":"اس سبق میں آپ بولنے کی مشق اور A2 ماک امتحان سیکھیں گے۔ پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"},"structure":"introduce → ask → describe → plan","rules":[{"title":"Part 1","detail_en":"Introduce yourself: name, origin, job, hobby, German course.","detail_ur":""},{"title":"Part 2","detail_en":"Ask and answer questions about a everyday topic: shopping, travel, health, work.","detail_ur":""},{"title":"Part 3","detail_en":"Plan something together: a trip, a party, a visit. Suggest, accept and decline.","detail_ur":""}],"examples":[{"de":"Ich würde gern am Wochenende einen Ausflug machen.","en":"I would like to go on a trip at the weekend.","ur":"میں ہفتے کے آخر میں سیر پر جانا چاہوں گا۔","kind":"positive"},{"de":"Was hältst du davon, wenn wir uns um zehn Uhr treffen?","en":"What do you think about meeting at ten?","ur":"کیا خیال ہے کہ ہم دس بجے ملیں؟","kind":"positive"},{"de":"Das ist eine gute Idee. Ich bringe etwas zu essen mit.","en":"That is a good idea. I will bring some food.","ur":"یہ اچھا خیال ہے۔ میں کھانا لاؤں گا۔","kind":"positive"}],"common_mistakes":[{"wrong":"I will only answer with one word.","right":"Answer in full sentences and add one detail.","why_en":"Full sentences demonstrate grammar and vocabulary.","why_ur":"مکمل جملوں میں جواب دیں۔"}],"exercises":[{"type":"multiple_choice","prompt":"What should you do in a planning task?","answer":"Make suggestions and react to your partner.","explanation":"Planning is interactive."},{"type":"fill_blank","prompt":"___ hältst du davon? (What do you think?)","answer":"Was","explanation":"Was hältst du davon?"},{"type":"short_answer","prompt":"Invite your partner to meet on Saturday.","answer":"Wollen wir uns am Samstag treffen?","explanation":"A natural invitation."}],"summary_en":"Practise the speaking tasks and complete a full mock exam.","summary_ur":"خلاصہ: بولنے کی مشق اور A2 ماک امتحان۔"}$ga$::jsonb, 12, 4, true)
  ) as v(slug, title, lesson_type, summary, content, estimated_minutes, sort_order, is_published)
where m.level_code = 'A2'
  and m.module_number = 7
on conflict (module_id, slug) do update
  set title = excluded.title,
      lesson_type = excluded.lesson_type,
      summary = excluded.summary,
      content = excluded.content,
      estimated_minutes = excluded.estimated_minutes,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- ---------------------------------------------------------------------------
-- Grammar topics
-- ---------------------------------------------------------------------------
insert into public.grammar_topics
  (level_code, slug, title, description, key_points, sort_order, is_published)
values
  ('A2', 'a2-dative', 'The dative case', 'The dative marks the indirect object and follows certain prepositions and verbs.', $ga$["Articles: dem (m/n), der (f), den + -n (plural).","Indirect object: Ich gebe dem Kind ein Buch.","Dative verbs: helfen, danken, gefallen, gehören, passen.","Personal pronouns: mir, dir, ihm, ihr, uns, euch, ihnen."]$ga$::jsonb, 1, true),
  ('A2', 'a2-accusative-vs-dative', 'Accusative versus dative', 'Decide the case by the verb and by the preposition.', $ga$["Direct object → accusative: Ich kaufe den Apfel.","Indirect object → dative: Ich gebe dem Kind den Apfel.","Some verbs take only dative: Ich helfe dir.","Learn verb patterns as chunks, not word by word."]$ga$::jsonb, 2, true),
  ('A2', 'a2-two-way-prepositions', 'Two-way prepositions', 'Nine prepositions take accusative for movement and dative for position.', $ga$["Movement/direction → accusative: Ich gehe in die Küche.","Position → dative: Ich bin in der Küche.","an, auf, hinter, in, neben, über, unter, vor, zwischen","Ask Wohin? for movement and Wo? for position."]$ga$::jsonb, 3, true),
  ('A2', 'a2-reflexive-verbs', 'Reflexive verbs', 'Reflexive verbs use a pronoun that refers back to the subject.', $ga$["Accusative reflexive: mich, dich, sich, uns, euch, sich.","ich freue mich, du freust dich, er freut sich","Some verbs also take a dative reflexive pronoun: Ich wasche mir die Hände.","Common verbs: sich freuen, sich interessieren, sich beeilen, sich erinnern."]$ga$::jsonb, 4, true),
  ('A2', 'a2-perfekt-haben', 'Perfekt with haben', 'Most verbs form the spoken past with haben + past participle.', $ga$["haben (position 2) + participle (end): Ich habe gearbeitet.","Regular participles: ge- + stem + -t (gearbeitet, gelernt).","Irregular participles end in -en (gesehen, gegessen).","Verbs with inseparable prefixes have no ge-: besucht, verstanden."]$ga$::jsonb, 5, true),
  ('A2', 'a2-perfekt-sein', 'Perfekt with sein', 'Verbs of movement and change of state use sein instead of haben.', $ga$["Ich bin nach Berlin gefahren.","Sie ist eingeschlafen. / Er ist aufgestanden.","sein: ich bin, du bist, er ist, wir sind, ihr seid, sie sind","Bleiben and passieren also use sein: Ich bin zu Hause geblieben."]$ga$::jsonb, 6, true),
  ('A2', 'a2-praeteritum', 'Präteritum: the written past', 'The simple past is common in writing and with a few frequent verbs in speech.', $ga$["sein: war, warst, war, waren, wart, waren","haben: hatte, hattest, hatte, hatten, hattet, hatten","Modal verbs: konnte, musste, wollte, durfte, sollte","Regular verbs: machte, lernte, arbeitete."]$ga$::jsonb, 7, true),
  ('A2', 'a2-future', 'Talking about the future', 'Use werden + infinitive, or the present tense with a future time expression.', $ga$["werden: ich werde, du wirst, er wird, wir werden, ihr werdet, sie werden","Morgen werde ich meine Familie besuchen.","The present often expresses the future: Nächste Woche fahre ich nach Köln.","Use werden for plans, predictions and promises."]$ga$::jsonb, 8, true),
  ('A2', 'a2-subordinate-clauses', 'Subordinate clauses with weil, dass and wenn', 'After these conjunctions the conjugated verb moves to the end.', $ga$["Ich bleibe zu Hause, weil ich krank bin.","Ich glaube, dass er Recht hat.","Wenn ich Zeit habe, gehe ich schwimmen.","The main clause keeps normal verb-second order."]$ga$::jsonb, 9, true),
  ('A2', 'a2-connectors', 'Connectors: deshalb, trotzdem, außerdem', 'Connectors link ideas and change the word order that follows them.', $ga$["deshalb / darum → result: Ich war krank, deshalb blieb ich zu Hause.","trotzdem → contrast: Es regnet, trotzdem gehen wir spazieren.","außerdem → addition: Sie arbeitet viel, außerdem hat sie zwei Kinder.","After these adverbs, the verb comes second."]$ga$::jsonb, 10, true),
  ('A2', 'a2-relative-clauses', 'Introduction to relative clauses', 'Relative clauses describe a noun and put the conjugated verb at the end.', $ga$["Der Mann, der dort steht, ist mein Lehrer.","Die Frau, die ich kenne, wohnt in Berlin.","Das Buch, das auf dem Tisch liegt, ist neu.","The relative pronoun agrees with the noun in gender and number, and its case depends on its role."]$ga$::jsonb, 11, true),
  ('A2', 'a2-comparatives', 'Comparative and superlative', 'Compare things with -er and am ...-sten.', $ga$["schnell → schneller → am schnellsten","Irregular: gut → besser → am besten; viel → mehr → am meisten","Use als for comparisons: Berlin ist größer als Bonn.","Use wie for equality: Er ist so groß wie ich."]$ga$::jsonb, 12, true)
on conflict (level_code, slug) do update
  set title = excluded.title,
      description = excluded.description,
      key_points = excluded.key_points,
      sort_order = excluded.sort_order,
      is_published = excluded.is_published,
      updated_at = now();

-- ---------------------------------------------------------------------------
-- Vocabulary
-- ---------------------------------------------------------------------------
insert into public.vocabulary
  (level_code, category, german_word, article, plural_form, part_of_speech,
   english_meaning, urdu_meaning, example_sentence, example_translation_en,
   example_translation_ur, is_published)
values
  ('A2', 'Work & education', 'Arbeit', 'die', '-en', 'noun', 'work / job', 'کام / نوکری', 'Die Arbeit macht mir Spaß.', 'I enjoy the work.', '', true),
  ('A2', 'Work & education', 'Beruf', 'der', '-e', 'noun', 'profession', 'پیشہ', 'Was ist Ihr Beruf?', 'What is your profession?', '', true),
  ('A2', 'Work & education', 'Stelle', 'die', '-n', 'noun', 'position / job', 'آسامی', 'Ich suche eine neue Stelle.', 'I am looking for a new job.', '', true),
  ('A2', 'Work & education', 'Gehalt', 'das', 'Gehälter', 'noun', 'salary', 'تنخواہ', 'Das Gehalt ist fair.', 'The salary is fair.', '', true),
  ('A2', 'Work & education', 'Bewerbung', 'die', '-en', 'noun', 'application', 'درخواست', 'Ich schreibe eine Bewerbung.', 'I am writing an application.', '', true),
  ('A2', 'Work & education', 'Kurs', 'der', '-e', 'noun', 'course', 'کورس', 'Der Kurs beginnt im September.', 'The course starts in September.', '', true),
  ('A2', 'Work & education', 'Prüfung', 'die', '-en', 'noun', 'exam', 'امتحان', 'Die Prüfung war schwer.', 'The exam was difficult.', '', true),
  ('A2', 'Work & education', 'Zertifikat', 'das', '-e', 'noun', 'certificate', 'سرٹیفکیٹ', 'Ich möchte das A2-Zertifikat machen.', 'I would like to take the A2 certificate.', '', true),
  ('A2', 'Travel', 'Reise', 'die', '-n', 'noun', 'trip / journey', 'سفر', 'Die Reise war sehr schön.', 'The trip was very nice.', '', true),
  ('A2', 'Travel', 'Fahrkarte', 'die', '-n', 'noun', 'ticket', 'ٹکٹ', 'Ich kaufe eine Fahrkarte nach Köln.', 'I am buying a ticket to Cologne.', '', true),
  ('A2', 'Travel', 'Flughafen', 'der', 'Flughäfen', 'noun', 'airport', 'ہوائی اڈہ', 'Der Flughafen ist weit von der Stadt.', 'The airport is far from the city.', '', true),
  ('A2', 'Travel', 'Verspätung', 'die', '-en', 'noun', 'delay', 'تاخیر', 'Der Zug hat zwanzig Minuten Verspätung.', 'The train is twenty minutes late.', '', true),
  ('A2', 'Travel', 'Unterkunft', 'die', 'Unterkünfte', 'noun', 'accommodation', 'رہائش', 'Wir suchen eine günstige Unterkunft.', 'We are looking for affordable accommodation.', '', true),
  ('A2', 'Travel', 'buchen', null, null, 'verb', 'to book', 'بک کرنا', 'Ich möchte ein Hotel buchen.', 'I would like to book a hotel.', '', true),
  ('A2', 'Travel', 'verpassen', null, null, 'verb', 'to miss', 'چھوڑ دینا', 'Ich habe den Bus verpasst.', 'I missed the bus.', '', true),
  ('A2', 'Travel', 'Koffer', 'der', '-', 'noun', 'suitcase', 'سوٹ کیس', 'Mein Koffer ist zu schwer.', 'My suitcase is too heavy.', '', true),
  ('A2', 'Health', 'Kopfschmerzen', 'die', 'Kopfschmerzen', 'noun', 'headache', 'سر درد', 'Ich habe seit gestern Kopfschmerzen.', 'I have had a headache since yesterday.', '', true),
  ('A2', 'Health', 'Fieber', 'das', null, 'noun', 'fever', 'بخار', 'Er hat hohes Fieber.', 'He has a high fever.', '', true),
  ('A2', 'Health', 'Husten', 'der', null, 'noun', 'cough', 'کھانسی', 'Der Husten ist noch nicht besser.', 'The cough is not better yet.', '', true),
  ('A2', 'Health', 'Erkältung', 'die', '-en', 'noun', 'cold', 'نزلہ زکام', 'Ich habe eine Erkältung.', 'I have a cold.', '', true),
  ('A2', 'Health', 'Tablette', 'die', '-n', 'noun', 'tablet / pill', 'گولی', 'Nehmen Sie die Tablette nach dem Essen.', 'Take the tablet after the meal.', '', true),
  ('A2', 'Health', 'Rezept', 'das', '-e', 'noun', 'prescription / recipe', 'نسخہ', 'Der Arzt schreibt ein Rezept.', 'The doctor writes a prescription.', '', true),
  ('A2', 'Health', 'sich fühlen', null, null, 'verb', 'to feel', 'محسوس کرنا', 'Ich fühle mich heute besser.', 'I feel better today.', '', true),
  ('A2', 'Health', 'Behandlung', 'die', '-en', 'noun', 'treatment', 'علاج', 'Die Behandlung dauert zwei Wochen.', 'The treatment lasts two weeks.', '', true),
  ('A2', 'Housing', 'Miete', 'die', '-n', 'noun', 'rent', 'کرایہ', 'Die Miete ist zu hoch.', 'The rent is too high.', '', true),
  ('A2', 'Housing', 'Nebenkosten', 'die', 'Nebenkosten', 'noun', 'additional costs', 'اضافی اخراجات', 'Die Nebenkosten sind im Preis enthalten.', 'Additional costs are included in the price.', '', true),
  ('A2', 'Housing', 'Vermieter', 'der', '-', 'noun', 'landlord', 'مالک مکان', 'Der Vermieter wohnt im Erdgeschoss.', 'The landlord lives on the ground floor.', '', true),
  ('A2', 'Housing', 'Heizung', 'die', '-en', 'noun', 'heating', 'حرارت کا نظام', 'Die Heizung funktioniert nicht.', 'The heating is not working.', '', true),
  ('A2', 'Housing', 'Balkon', 'der', '-e', 'noun', 'balcony', 'بالکن', 'Die Wohnung hat einen Balkon.', 'The flat has a balcony.', '', true),
  ('A2', 'Housing', 'Umzug', 'der', 'Umzüge', 'noun', 'move / relocation', 'شفٹنگ', 'Der Umzug ist nächste Woche.', 'The move is next week.', '', true),
  ('A2', 'Housing', 'Kaution', 'die', '-en', 'noun', 'deposit', 'ضمانت', 'Die Kaution beträgt zwei Monatsmieten.', 'The deposit is two months'' rent.', '', true),
  ('A2', 'Housing', 'Hausordnung', 'die', '-en', 'noun', 'house rules', 'گھر کے قواعد', 'Bitte lesen Sie die Hausordnung.', 'Please read the house rules.', '', true),
  ('A2', 'Technology', 'Handy', 'das', '-s', 'noun', 'mobile phone', 'موبائل فون', 'Mein Handy ist kaputt.', 'My phone is broken.', '', true),
  ('A2', 'Technology', 'Laptop', 'der', '-s', 'noun', 'laptop', 'لیپ ٹاپ', 'Ich arbeite am Laptop.', 'I work on the laptop.', '', true),
  ('A2', 'Technology', 'WLAN', 'das', '-s', 'noun', 'Wi-Fi', 'وائی فائی', 'Das WLAN funktioniert nicht.', 'The Wi-Fi is not working.', '', true),
  ('A2', 'Technology', 'Passwort', 'das', 'Passwörter', 'noun', 'password', 'پاس ورڈ', 'Ich habe mein Passwort vergessen.', 'I forgot my password.', '', true),
  ('A2', 'Technology', 'Bildschirm', 'der', '-e', 'noun', 'screen', 'اسکرین', 'Der Bildschirm ist zu klein.', 'The screen is too small.', '', true),
  ('A2', 'Technology', 'App', 'die', '-s', 'noun', 'app', 'ایپ', 'Diese App ist sehr nützlich.', 'This app is very useful.', '', true),
  ('A2', 'Technology', 'funktionieren', null, null, 'verb', 'to work / function', 'کام کرنا', 'Der Drucker funktioniert wieder.', 'The printer is working again.', '', true),
  ('A2', 'Technology', 'herunterladen', null, null, 'verb', 'to download', 'ڈاؤن لوڈ کرنا', 'Laden Sie die Datei herunter.', 'Download the file.', '', true),
  ('A2', 'Shopping & services', 'Rechnung', 'die', '-en', 'noun', 'bill / invoice', 'بل', 'Die Rechnung, bitte.', 'The bill, please.', '', true),
  ('A2', 'Shopping & services', 'Quittung', 'die', '-en', 'noun', 'receipt', 'رسید', 'Kann ich eine Quittung bekommen?', 'Can I get a receipt?', '', true),
  ('A2', 'Shopping & services', 'Rabatt', 'der', '-e', 'noun', 'discount', 'رعایت', 'Heute gibt es zehn Prozent Rabatt.', 'There is a ten percent discount today.', '', true),
  ('A2', 'Shopping & services', 'umtauschen', null, null, 'verb', 'to exchange', 'تبدیل کرنا', 'Kann ich die Jacke umtauschen?', 'Can I exchange the jacket?', '', true),
  ('A2', 'Shopping & services', 'Öffnungszeiten', 'die', 'Öffnungszeiten', 'noun', 'opening hours', 'کھلنے کے اوقات', 'Die Öffnungszeiten sind auf der Website.', 'The opening hours are on the website.', '', true),
  ('A2', 'Shopping & services', 'Kundenservice', 'der', null, 'noun', 'customer service', 'کسٹمر سروس', 'Der Kundenservice hat mir geholfen.', 'Customer service helped me.', '', true),
  ('A2', 'Shopping & services', 'Lieferung', 'die', '-en', 'noun', 'delivery', 'ڈیلیوری', 'Die Lieferung kommt am Freitag.', 'The delivery arrives on Friday.', '', true),
  ('A2', 'Shopping & services', 'Bestellung', 'die', '-en', 'noun', 'order', 'آرڈر', 'Meine Bestellung ist noch nicht da.', 'My order is not here yet.', '', true),
  ('A2', 'Feelings & opinions', 'Meinung', 'die', '-en', 'noun', 'opinion', 'رائے', 'Meiner Meinung nach ist das richtig.', 'In my opinion that is correct.', '', true),
  ('A2', 'Feelings & opinions', 'zufrieden', null, null, 'adjective', 'satisfied', 'مطمئن', 'Ich bin mit dem Ergebnis zufrieden.', 'I am satisfied with the result.', '', true),
  ('A2', 'Feelings & opinions', 'enttäuscht', null, null, 'adjective', 'disappointed', 'مایوس', 'Sie war von dem Film enttäuscht.', 'She was disappointed by the film.', '', true),
  ('A2', 'Feelings & opinions', 'sich freuen', null, null, 'verb', 'to be glad', 'خوش ہونا', 'Ich freue mich auf den Urlaub.', 'I am looking forward to the holiday.', '', true),
  ('A2', 'Feelings & opinions', 'Angst', 'die', 'Ängste', 'noun', 'fear', 'خوف', 'Ich habe Angst vor Prüfungen.', 'I am afraid of exams.', '', true),
  ('A2', 'Feelings & opinions', 'hoffen', null, null, 'verb', 'to hope', 'امید کرنا', 'Ich hoffe, dass du kommst.', 'I hope that you come.', '', true),
  ('A2', 'Feelings & opinions', 'nervös', null, null, 'adjective', 'nervous', 'گھبرایا ہوا', 'Vor der Prüfung bin ich nervös.', 'I am nervous before the exam.', '', true),
  ('A2', 'Feelings & opinions', 'überzeugt', null, null, 'adjective', 'convinced', 'قائل', 'Ich bin überzeugt, dass das klappt.', 'I am convinced that it will work.', '', true),
  ('A2', 'Environment & society', 'Umwelt', 'die', null, 'noun', 'environment', 'ماحول', 'Wir müssen die Umwelt schützen.', 'We must protect the environment.', '', true),
  ('A2', 'Environment & society', 'Müll', 'der', null, 'noun', 'rubbish', 'کچرا', 'Der Müll wird am Dienstag abgeholt.', 'The rubbish is collected on Tuesday.', '', true),
  ('A2', 'Environment & society', 'Energie', 'die', '-n', 'noun', 'energy', 'توانائی', 'Wir sparen Energie im Haushalt.', 'We save energy at home.', '', true),
  ('A2', 'Environment & society', 'Verkehr', 'der', null, 'noun', 'traffic', 'ٹریفک', 'Der Verkehr ist heute schlimm.', 'The traffic is bad today.', '', true),
  ('A2', 'Environment & society', 'Nachbarschaft', 'die', '-en', 'noun', 'neighbourhood', 'پڑوس', 'Die Nachbarschaft ist sehr freundlich.', 'The neighbourhood is very friendly.', '', true),
  ('A2', 'Environment & society', 'Gemeinde', 'die', '-n', 'noun', 'community / municipality', 'کمیونٹی', 'Die Gemeinde organisiert ein Fest.', 'The community is organising a festival.', '', true),
  ('A2', 'Environment & society', 'sparen', null, null, 'verb', 'to save', 'بچانا', 'Ich möchte Geld sparen.', 'I would like to save money.', '', true),
  ('A2', 'Environment & society', 'schützen', null, null, 'verb', 'to protect', 'تحفظ دینا', 'Wir schützen die Natur.', 'We protect nature.', '', true),
  ('A2', 'Connectors', 'weil', null, null, 'conjunction', 'because', 'کیونکہ', 'Ich bleibe zu Hause, weil ich krank bin.', 'I am staying home because I am ill.', '', true),
  ('A2', 'Connectors', 'dass', null, null, 'conjunction', 'that', 'کہ', 'Ich glaube, dass er Recht hat.', 'I think that he is right.', '', true),
  ('A2', 'Connectors', 'wenn', null, null, 'conjunction', 'if / when', 'اگر / جب', 'Wenn ich Zeit habe, gehe ich schwimmen.', 'If I have time, I go swimming.', '', true),
  ('A2', 'Connectors', 'trotzdem', null, null, 'adverb', 'nevertheless', 'پھر بھی', 'Es regnet, trotzdem gehen wir spazieren.', 'It is raining; nevertheless we are going for a walk.', '', true),
  ('A2', 'Connectors', 'deshalb', null, null, 'adverb', 'therefore', 'اسی لیے', 'Ich war krank, deshalb bin ich zu Hause geblieben.', 'I was ill, so I stayed at home.', '', true),
  ('A2', 'Connectors', 'außerdem', null, null, 'adverb', 'besides', 'اس کے علاوہ', 'Sie arbeitet viel, außerdem hat sie zwei Kinder.', 'She works a lot; besides, she has two children.', '', true),
  ('A2', 'Connectors', 'obwohl', null, null, 'conjunction', 'although', 'اگرچہ', 'Obwohl es regnet, gehen wir raus.', 'Although it is raining, we are going out.', '', true),
  ('A2', 'Connectors', 'während', null, null, 'conjunction', 'while / during', 'دوران', 'Während ich koche, höre ich Musik.', 'While I cook, I listen to music.', '', true),
  ('A2', 'Common verbs', 'empfehlen', null, null, 'verb', 'to recommend', 'تجویز کرنا', 'Können Sie ein Restaurant empfehlen?', 'Can you recommend a restaurant?', '', true),
  ('A2', 'Common verbs', 'vereinbaren', null, null, 'verb', 'to arrange', 'طے کرنا', 'Wir vereinbaren einen Termin.', 'We are arranging an appointment.', '', true),
  ('A2', 'Common verbs', 'verschieben', null, null, 'verb', 'to postpone', 'مؤخر کرنا', 'Können wir das Treffen verschieben?', 'Can we postpone the meeting?', '', true),
  ('A2', 'Common verbs', 'sich bewerben', null, null, 'verb', 'to apply', 'درخواست دینا', 'Ich bewerbe mich um die Stelle.', 'I am applying for the position.', '', true),
  ('A2', 'Common verbs', 'teilnehmen', null, null, 'verb', 'to take part', 'حصہ لینا', 'Ich nehme am Kurs teil.', 'I am taking part in the course.', '', true),
  ('A2', 'Common verbs', 'sich anmelden', null, null, 'verb', 'to register', 'رجسٹر ہونا', 'Ich melde mich für die Prüfung an.', 'I am registering for the exam.', '', true),
  ('A2', 'Common verbs', 'sich erinnern', null, null, 'verb', 'to remember', 'یاد کرنا', 'Ich erinnere mich an den Namen.', 'I remember the name.', '', true),
  ('A2', 'Common verbs', 'besprechen', null, null, 'verb', 'to discuss', 'گفتگو کرنا', 'Wir besprechen das Problem morgen.', 'We will discuss the problem tomorrow.', '', true)
on conflict (level_code, (lower(german_word)), (coalesce(article, ''))) do update
  set category = excluded.category,
      plural_form = excluded.plural_form,
      part_of_speech = excluded.part_of_speech,
      english_meaning = excluded.english_meaning,
      urdu_meaning = excluded.urdu_meaning,
      example_sentence = excluded.example_sentence,
      example_translation_en = excluded.example_translation_en,
      example_translation_ur = excluded.example_translation_ur,
      is_published = excluded.is_published,
      updated_at = now();

-- ---------------------------------------------------------------------------
-- Verify
-- ---------------------------------------------------------------------------
select 'modules' as table_name, count(*) as a2_rows
from public.modules where level_code = 'A2'
union all
select 'lessons', count(*)
from public.lessons l
join public.modules m on m.id = l.module_id
where m.level_code = 'A2'
union all
select 'vocabulary', count(*)
from public.vocabulary where level_code = 'A2'
union all
select 'grammar_topics', count(*)
from public.grammar_topics where level_code = 'A2'
order by table_name;

commit;
