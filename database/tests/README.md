# Local database verification

These files let you apply the real migrations to a throwaway PostgreSQL
instance and prove that RLS behaves as documented. **They are for local
development only** — never run the stub against a real Supabase project.

| File | Purpose |
|---|---|
| `0000_local_supabase_stub.sql` | minimal stand-in for Supabase's `auth` schema, `auth.uid()` and roles |
| `rls_smoke_test.sql` | fixtures + assertions for isolation, grants and profile protection |

## With a local PostgreSQL server

```bash
createdb germanai_test

psql -d germanai_test -v ON_ERROR_STOP=1 -f database/tests/0000_local_supabase_stub.sql
psql -d germanai_test -v ON_ERROR_STOP=1 -f database/migrations/0001_initial_schema.sql
psql -d germanai_test -v ON_ERROR_STOP=1 -f database/migrations/0002_rls_policies.sql
psql -d germanai_test -v ON_ERROR_STOP=1 -f database/tests/rls_smoke_test.sql
```

Expected output includes:

```text
NOTICE:  PASS: profile, progress isolation and curriculum read
NOTICE:  PASS: cross-user progress insert blocked
NOTICE:  PASS: profile role escalation blocked
NOTICE:  PASS: curriculum write blocked
NOTICE:  PASS: own progress insert
NOTICE:  PASS: anon has no table access
```

## With Docker

```bash
docker run -d --name germanai-pg -e POSTGRES_PASSWORD=test -p 55433:5432 postgres:17-alpine
sleep 3
export PGPASSWORD=test
createdb -h localhost -p 55433 -U postgres germanai_test
psql -h localhost -p 55433 -U postgres -d germanai_test -v ON_ERROR_STOP=1 \
  -f database/tests/0000_local_supabase_stub.sql
psql -h localhost -p 55433 -U postgres -d germanai_test -v ON_ERROR_STOP=1 \
  -f database/migrations/0001_initial_schema.sql
psql -h localhost -p 55433 -U postgres -d germanai_test -v ON_ERROR_STOP=1 \
  -f database/migrations/0002_rls_policies.sql
psql -h localhost -p 55433 -U postgres -d germanai_test -v ON_ERROR_STOP=1 \
  -f database/tests/rls_smoke_test.sql
docker rm -f germanai-pg
```

Verified on PostgreSQL 17.11 during Phase 1.

## Against real Supabase

Use the REST-level checks in [`../README.md`](../README.md) §4, because
Supabase manages `auth.users` itself and you cannot `SET ROLE` directly through
the SQL editor.
