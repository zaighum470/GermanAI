-- =============================================================================
-- RLS + privilege smoke test (run after 0001 and 0002)
-- =============================================================================
-- Verifies:
--   * the auth trigger bootstraps profile/preferences/streak rows
--   * students cannot read another student's learning records
--   * students cannot insert records owned by another student
--   * students cannot escalate their profile role
--   * students cannot write to the curriculum
--   * students can insert their own progress
--   * the anon role has no table access
--
-- The script is idempotent: it removes its fixtures first.
-- =============================================================================
\set ON_ERROR_STOP on

delete from auth.users
where id in (
  '11111111-1111-1111-1111-111111111111',
  '22222222-2222-2222-2222-222222222222'
);
delete from public.vocabulary where level_code = 'A1' and category = 'rls_test';
-- Use a high module number so the test never deletes authored curriculum.
delete from public.modules where level_code = 'A1' and module_number = 99;

insert into auth.users (id, email) values
  ('11111111-1111-1111-1111-111111111111', 'student-a@example.com'),
  ('22222222-2222-2222-2222-222222222222', 'student-b@example.com');

select count(*) = 2 as profiles_created from public.profiles;
select count(*) = 2 as prefs_created from public.student_preferences;
select count(*) = 2 as streaks_created from public.learning_streaks;

insert into public.modules (level_code, module_number, title, sort_order, is_published)
values ('A1', 99, 'RLS test module', 99, true);

insert into public.lessons (module_id, slug, title, sort_order, is_published)
select id, 'rls-test-lesson', 'RLS test lesson', 1, true
from public.modules where level_code = 'A1' and module_number = 99;

insert into public.vocabulary (level_code, category, german_word, english_meaning, is_published)
values ('A1', 'rls_test', 'RlsTestwort', 'test word', true);

-- Student B already has progress; student A must never see it.
insert into public.lesson_progress (user_id, lesson_id, status)
select '22222222-2222-2222-2222-222222222222', id, 'completed'
from public.lessons limit 1;

set role authenticated;
select set_config('request.jwt.claim.sub', '11111111-1111-1111-1111-111111111111', false);

do $$
declare
  visible_profiles int;
  visible_progress int;
  visible_vocab int;
begin
  select count(*) into visible_profiles from public.profiles;
  if visible_profiles <> 1 then
    raise exception 'FAIL: own profile count = %', visible_profiles;
  end if;

  select count(*) into visible_progress from public.lesson_progress;
  if visible_progress <> 0 then
    raise exception 'FAIL: cross-user progress visible = %', visible_progress;
  end if;

  select count(*) into visible_vocab
  from public.vocabulary where category = 'rls_test';
  if visible_vocab <> 1 then
    raise exception 'FAIL: published test vocab count = %', visible_vocab;
  end if;

  raise notice 'PASS: profile, progress isolation and curriculum read';

  begin
    insert into public.lesson_progress (user_id, lesson_id)
    select '22222222-2222-2222-2222-222222222222', id from public.lessons limit 1;
    raise exception 'FAIL: cross-user progress insert allowed';
  exception when insufficient_privilege then
    raise notice 'PASS: cross-user progress insert blocked';
  end;

  begin
    update public.profiles set role = 'admin'
    where id = '11111111-1111-1111-1111-111111111111';
    raise exception 'FAIL: role escalation allowed';
  exception when insufficient_privilege then
    raise notice 'PASS: profile role escalation blocked';
  end;

  begin
    insert into public.vocabulary (level_code, category, german_word, english_meaning)
    values ('A1', 'hack', 'Hack', 'hack');
    raise exception 'FAIL: curriculum write allowed';
  exception when insufficient_privilege then
    raise notice 'PASS: curriculum write blocked';
  end;

  insert into public.lesson_progress (user_id, lesson_id)
  select '11111111-1111-1111-1111-111111111111', id from public.lessons limit 1;
  raise notice 'PASS: own progress insert';
end
$$;

set role anon;

do $$
begin
  begin
    perform 1 from public.vocabulary limit 1;
    raise exception 'FAIL: anon read allowed';
  exception when insufficient_privilege then
    raise notice 'PASS: anon has no table access';
  end;
end
$$;
