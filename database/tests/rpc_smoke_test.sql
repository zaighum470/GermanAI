-- Local RPC verification for migration 0003 (run after 0001-0003).
insert into auth.users (id, email, raw_user_meta_data)
values (
  '11111111-1111-1111-1111-111111111111',
  'local@test.dev',
  '{"full_name": "Local Tester"}'::jsonb
)
on conflict (id) do nothing;

select set_config('request.jwt.claim.sub', '11111111-1111-1111-1111-111111111111', false);

-- This exact call raised 42804 before the ::integer casts were added.
select 'activity' as check, *
from public.record_study_activity(5, 10, 1, 0, 0);

select 'streak' as check, current_streak, longest_streak, total_active_days
from public.learning_streaks
where user_id = '11111111-1111-1111-1111-111111111111';

select 'daily' as check, minutes_spent, xp, lessons_completed
from public.daily_activity
where user_id = '11111111-1111-1111-1111-111111111111';

-- Second call on the same day must accumulate, not duplicate, the row.
select 'activity2' as check, *
from public.record_study_activity(5, 5, 0, 0, 0);

select 'minutes_after_two_calls' as check, minutes_spent, xp
from public.daily_activity
where user_id = '11111111-1111-1111-1111-111111111111';
