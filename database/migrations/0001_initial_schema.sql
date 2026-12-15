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
