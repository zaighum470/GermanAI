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
