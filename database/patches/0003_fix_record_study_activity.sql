-- =============================================================================
-- PATCH — fix record_study_activity result-type mismatch (42804)
-- =============================================================================
-- Symptom (live app, after sign-in):
--   POST /rest/v1/rpc/record_study_activity -> 42804
--   "structure of query does not match function result type"
--   "Returned type smallint does not match expected type integer in column 5."
--
-- Cause: daily_activity counters are smallint, while the function's RETURNS
-- TABLE declares integer. PostgreSQL does not widen implicitly in RETURN QUERY.
--
-- This replaces only the function. Safe to run repeatedly (create or replace).
-- Paste this whole file into the Supabase SQL editor and run it once.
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

-- Execution privileges (idempotent)
revoke execute on function public.record_study_activity(integer, integer, integer, integer, integer, date)
  from public, anon;
grant execute on function public.record_study_activity(integer, integer, integer, integer, integer, date)
  to authenticated;
