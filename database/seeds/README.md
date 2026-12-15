# Generated curriculum seeds

`scripts/build_seed_sql.py` (Phase 4) writes idempotent SQL files here from the
reviewed JSON in `curriculum/a1` and `curriculum/a2`.

Apply them in the Supabase SQL editor after the schema and RLS migrations:

```text
1. database/migrations/0001_initial_schema.sql
2. database/migrations/0002_rls_policies.sql
3. database/seeds/a1.sql
4. database/seeds/a2.sql
```

Seeding is never performed by the Streamlit app, so no service-role key is
required at runtime.
