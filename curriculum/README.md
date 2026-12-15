# Curriculum source files

Authored A1 and A2 content lives here, separated by level:

```text
curriculum/
├── a1/
│   ├── module_01_german_fundamentals.json
│   ├── ...
│   └── vocabulary_a1.json
└── a2/
    ├── module_01_grammar_development.json
    ├── ...
    └── vocabulary_a2.json
```

## Rules

- One JSON file per module, plus one vocabulary file per level.
- Every file declares `level_code` (`A1` or `A2`) and `module_number`.
- Lesson content follows the contract in `docs/ARCHITECTURE.md` §7.4.
- A1 and A2 never share a file. B1+ would add `curriculum/b1/` without touching
  the app or schema.
- Content is reviewed in Git, then converted to SQL seeds by
  `scripts/build_seed_sql.py` (Phase 4) and applied in the Supabase SQL editor.
- Nothing here is generated into the database automatically at app startup.

Phase 4 authors the A1 files; Phase 5 authors A2.
