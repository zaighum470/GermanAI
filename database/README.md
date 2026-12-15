# Database setup — GermanAI

GermanAI uses **Supabase PostgreSQL** for all persistent data. The Streamlit
app never uses SQLite and never touches the service-role key.

## 1. Create the project

1. Create a project at <https://supabase.com> (free tier is sufficient for the
   MVP).
2. Copy **Project URL** and the **anon / publishable key** from
   *Project Settings → API*.
3. Put them in `.env` locally and in *Streamlit → App settings → Secrets* in
   production.

## 2. Apply the migrations (in order)

Open **SQL Editor** in the Supabase dashboard and run the entire contents of:

1. `migrations/0001_initial_schema.sql`
2. `migrations/0002_rls_policies.sql`
3. `migrations/0003_learning_functions.sql`

Or, with the Supabase CLI linked to your project:

```bash
supabase login
supabase link --project-ref <your-project-ref>
supabase db push
```

Both files are idempotent enough to be re-run while developing, but the
canonical approach is one run per migration.

### Updating an existing project

If the app shows **"We could not load your data"** or
`42804 structure of query does not match function result type` when recording
study activity, the project was created before the `record_study_activity`
fix. Run `patches/0003_fix_record_study_activity.sql` once in the SQL editor.
It only replaces that function (`create or replace`) and is safe to re-run.

To confirm the fix, run this in the SQL editor and expect a row, not an error:

```sql
select * from public.record_study_activity(1, 1, 0, 0, 0);
```

### What 0001 creates

* the 22 application tables;
* indexes (including trigram indexes for vocabulary search);
* check constraints, foreign keys and `updated_at` triggers;
* the CEFR reference rows (`absolute_beginner`, `A1`, `A2`);
* `handle_new_user()` — an `auth.users` trigger that creates a profile,
  default preferences and a streak row for every new student.

### What 0002 creates

* RLS enabled on all 22 tables;
* read-only access to published curriculum for students;
* owner-only policies (`user_id = auth.uid()`) for learning records;
* column-level grants on `profiles` so students cannot change `role` or
  `email` (prevents privilege escalation);
* no table privileges at all for the `anon` role.

> **Important:** curriculum rows (`cefr_levels`, `modules`, `lessons`,
> `grammar_topics`, `vocabulary`) are writable only by `service_role`. Seed
> them from the SQL editor, never from the deployed app.

### What 0003 creates

* `record_study_activity()` — atomically adds study deltas, updates the
  caller's streak and returns today's totals;
* `refresh_achievements()` — awards newly earned badges and returns how many
  were new.

Both are `security definer` functions scoped to `auth.uid()`; execute is granted
to `authenticated` only. The counters in `daily_activity` are `smallint`, so the
RPC casts them to `integer` in its `RETURN QUERY` to match the declared result
type (without the casts PostgreSQL raises `42804` at call time).

## 3. Verify setup

Run these in the SQL editor:

```sql
-- All 22 tables should show rowsecurity = true
select tablename, rowsecurity
from pg_tables
where schemaname = 'public'
order by tablename;

-- Reference levels
select code, name, is_active from public.cefr_levels order by sort_order;

-- Policies per table
select tablename, policyname, cmd, roles
from pg_policies
where schemaname = 'public'
order by tablename, policyname;
```

Then, from the app project:

```bash
python scripts/check_connections.py
```

## 4. RLS smoke test (optional but recommended)

Create two test users through the app (or *Authentication → Users*), then run
the following in the SQL editor with `request.jwt.claims` simulated. The
simplest reliable check is to use the REST API with each user's access token:

```bash
# Replace values. Querying another user's row must return an empty array,
# never the other student's data.
curl "https://<project>.supabase.co/rest/v1/lesson_progress?select=*" \
  -H "apikey: <anon-key>" \
  -H "Authorization: Bearer <user-a-access-token>"
```

Also verify a student cannot modify the curriculum:

```bash
curl -X POST "https://<project>.supabase.co/rest/v1/vocabulary" \
  -H "apikey: <anon-key>" \
  -H "Authorization: Bearer <user-access-token>" \
  -H "Content-Type: application/json" \
  -d '{"level_code":"A1","category":"test","german_word":"Test","english_meaning":"test"}'
# Expected: 401/403 (permission denied) because students only have SELECT.
```

## 5. Backups and limits

* The Supabase free tier pauses projects after a week of inactivity; the app
  shows a friendly error if the database is unreachable.
* Enable *Point-in-time recovery* only if you move to a paid plan.
* Never put the service-role key in Streamlit secrets, `.env`, GitHub or logs.
