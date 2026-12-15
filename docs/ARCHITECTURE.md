# GermanAI — System Architecture

**Product:** GermanAI — Your Personal German Language Tutor
**Scope:** CEFR A1 and A2 only (with an `absolute_beginner` entry point into A1)
**Status:** Phase 1 (foundation) implemented. Phases 2–10 follow the roadmap in §12.

---

## 1. Design principles

1. **Learn, don't chat.** Every AI interaction has a pedagogical goal and a
   structured output contract. There are no autonomous agents with tools.
2. **The database is the source of truth.** Streamlit session state holds only
   temporary UI state; progress, history and preferences live in Supabase.
3. **Security by construction.** The app ships with the Supabase anon key only.
   Every data request carries the student's JWT and is filtered by RLS in
   PostgreSQL. The service-role key never enters the Streamlit process.
4. **CEFR discipline.** A1 chains never explain unexplained A2 grammar. Level is
   an explicit input to every educational prompt.
5. **Modular and replaceable.** UI, services, AI chains, audio providers and
   repositories are separate layers. The LLM, STT, TTS and pronunciation
   providers can be swapped without touching the UI.
6. **Deployable free-tier first.** Streamlit Community Cloud + Supabase + Groq,
   with no local persistent storage, no ngrok and no background workers.

### Non-goals for the MVP

- B1–C2 content (the schema and navigation already allow adding levels).
- Official Goethe/telc exam certification or claims of official scoring.
- Phoneme-level pronunciation scoring without an explicit pronunciation API.
- Real-time voice-to-voice conversation (audio is turn-based).

---

## 2. Complete system architecture

```mermaid
flowchart TB
    subgraph Browser["Student browser"]
        UI_BROWSER["Desktop / mobile browser<br/>audio recording via st.audio_input"]
    end

    subgraph Cloud["Streamlit Community Cloud"]
        APP["app.py<br/>auth gate · router · theme"]
        PAGES["views/*.py<br/>15 learning screens"]
        SESSION["Session layer<br/>st.session_state<br/>JWT + refresh token, UI only"]

        subgraph Backend["backend/ Python packages"]
            AUTH["auth/<br/>sign up · sign in · reset<br/>session refresh · guards"]
            SERVICES["services/<br/>grammar · vocabulary · conversation<br/>writing · quiz · reading · listening<br/>speaking · progress · tutor"]
            CHAINS["ai/chains/<br/>9 LCEL chains + Pydantic schemas"]
            PROMPTS["ai/prompts/<br/>versioned prompt files"]
            AUDIO["audio/<br/>STT · TTS · pronunciation<br/>validation"]
            REPOS["database/repositories/<br/>typed data access"]
            UTILS["utils/<br/>errors · logging · validation"]
        end
    end

    subgraph External["External services"]
        GOTRUE["Supabase Auth (GoTrue)<br/>email/password · reset"]
        PG[("Supabase PostgreSQL<br/>RLS enforced<br/>22 tables")]
        GROQ["Groq API<br/>GPT-OSS 120B / 20B"]
        WHISPER["Groq Whisper<br/>STT"]
        TTS["TTS provider<br/>edge-tts (default) / gTTS"]
        PRON["Optional: Azure Speech<br/>pronunciation assessment"]
    end

    UI_BROWSER -->|HTTPS| APP
    APP --> SESSION
    APP --> PAGES
    PAGES --> AUTH
    PAGES --> SERVICES
    SERVICES --> CHAINS
    SERVICES --> AUDIO
    SERVICES --> REPOS
    CHAINS --> PROMPTS
    CHAINS -->|"LCEL + Pydantic validation"| GROQ
    AUTH -->|"anon key"| GOTRUE
    REPOS -->|"anon key + student JWT"| PG
    AUDIO -->|"audio bytes"| WHISPER
    AUDIO -->|"text"| TTS
    AUDIO -.->|"optional scoring"| PRON
    GOTRUE --> PG
    GROQ --> CHAINS
```

**Key boundaries**

| Layer | May depend on | Must never do |
|---|---|---|
| `views/` + `app.py` | services, auth, ui | Write SQL or prompts directly |
| `services/` | chains, repositories, audio | Render Streamlit components |
| `ai/chains/` | schemas, prompts, LLM | Touch the database or UI |
| `database/repositories/` | Supabase client | Generate AI content |
| `audio/` | provider SDKs | Decide grades or persist data |

---

## 3. Application data flow

### 3.1 Authenticated request (example: writing evaluation)

```mermaid
sequenceDiagram
    autonumber
    actor S as Student
    participant UI as Streamlit page
    participant G as Auth guard
    participant SV as Writing service
    participant DB as Repository (JWT-scoped)
    participant PG as Supabase Postgres + RLS
    participant CH as LangChain chain
    participant L as Groq LLM

    S->>UI: Submit German text
    UI->>G: require_authenticated_session()
    G-->>UI: profile + preferences + access token
    UI->>SV: evaluate(submission, level=A2, language=both)
    SV->>DB: load recent mistakes + weak topics
    DB->>PG: SELECT ... WHERE user_id = auth.uid()
    PG-->>DB: rows (RLS-filtered)
    SV->>CH: prompt | llm.with_structured_output(WritingEvaluation)
    CH->>L: JSON-mode request (temperature 0.2)
    L-->>CH: JSON
    CH-->>SV: validated Pydantic model (retry once on validation error)
    SV->>DB: insert writing_submissions(ai_feedback, score, cefr estimate)
    DB->>PG: INSERT ... (RLS check)
    PG-->>DB: stored row
    SV-->>UI: typed evaluation + "AI estimate" disclaimer
    UI-->>S: corrections, improved text, vocabulary suggestions
```

### 3.2 Learning loop

```mermaid
flowchart LR
    A["Onboarding<br/>level · goal · minutes · language"] --> B["Placement<br/>(optional)"]
    B --> C["Dashboard<br/>today's plan"]
    C --> D["Learning path<br/>modules & lessons"]
    D --> E["Lesson +<br/>grammar coach"]
    E --> F["Practice<br/>vocab · speaking · listening<br/>reading · writing"]
    F --> G["Quiz / mock exam"]
    G --> H["Progress analytics<br/>weak topics · streaks"]
    H --> I["Recommendation chain"]
    I --> C
```

**Persistence rules**

| Data | Location | Lifetime |
|---|---|---|
| JWT + refresh token | `st.session_state` | browser session (refresh on 401) |
| Current page/widget state | `st.session_state` | one browser session |
| Profile, preferences, progress | Supabase | permanent |
| Chat history and summaries | Supabase | permanent |
| Audio bytes | memory only | request lifetime |
| Generated TTS audio | memory / `st.audio` | request lifetime |
| Curriculum | Supabase (seeded) | released content is read-only |

No cache, temp file or SQLite database is used for durable state, so the app is
safe on ephemeral Streamlit Cloud containers.

---

## 4. Security model

### Authentication

- Supabase Auth (email + password) with email confirmation and password reset.
- The app stores `access_token` and `refresh_token` in session state only.
- On a `401`, the auth service refreshes the token once and retries the request;
  if refresh fails, the student is signed out with a clear message.
- All pages call `require_authenticated_session()` before loading data.

### Authorisation (defence in depth)

1. **RLS on all 22 tables.** Student-owned tables use
   `user_id = auth.uid()`; curriculum is read-only for students.
2. **Least-privilege grants.** `anon` has no table privileges at all.
   `authenticated` gets only the operations each workflow needs.
3. **Column-level grants on `profiles`.** Students can update `full_name` and
   `onboarding_completed`, but not `role` or `email`.
4. **Parent-ownership checks.** `conversation_messages`, `quiz_questions`,
   `quiz_answers` and `vocabulary_reviews` verify ownership of their parent row.
5. **No service-role client in the codebase.** `config.py` rejects a
   service-role/secret key at startup. Seeding and administration happen in the
   Supabase SQL editor.

### Secrets

- Local: `.env` (git-ignored).
- Production: Streamlit secrets (git-ignored; template provided).
- Secrets use `SecretStr`; diagnostics only report `set`/`not set`.
- Logs never include headers, tokens or full prompt payloads containing PII.

### Input and output safety

- All student input is treated as data, never instructions; prompts delimit it
  with explicit XML-like sections and tell the model to ignore embedded
  instructions. Static curriculum text is authored, not user-generated.
- Pydantic validates every AI response; invalid output is retried once, then the
  UI shows a friendly failure instead of rendering raw model text.
- User text is escaped before any HTML rendering. Custom HTML is only used for
  static templates.
- Audio is validated (format, duration, size) before hitting the STT API.
- Rate limits (`RateLimitError`) and provider outages (`AIError`) are caught per
  feature, so one failing chain never breaks the dashboard.

---

## 5. Database design

### 5.1 ER diagram

```mermaid
erDiagram
    AUTH_USERS ||--|| PROFILES : "has profile"
    PROFILES ||--|| STUDENT_PREFERENCES : "has"
    PROFILES ||--|| LEARNING_STREAKS : "has"
    PROFILES ||--o{ LESSON_PROGRESS : "tracks"
    PROFILES ||--o{ STUDENT_VOCABULARY : "learns"
    PROFILES ||--o{ VOCABULARY_REVIEWS : "logs"
    PROFILES ||--o{ CONVERSATIONS : "starts"
    PROFILES ||--o{ QUIZ_ATTEMPTS : "takes"
    PROFILES ||--o{ WRITING_SUBMISSIONS : "submits"
    PROFILES ||--o{ SPEAKING_ATTEMPTS : "records"
    PROFILES ||--o{ LISTENING_ATTEMPTS : "completes"
    PROFILES ||--o{ READING_ATTEMPTS : "completes"
    PROFILES ||--o{ DAILY_ACTIVITY : "accumulates"
    PROFILES ||--o{ ACHIEVEMENTS : "earns"

    CEFR_LEVELS ||--o{ MODULES : "groups"
    MODULES ||--o{ LESSONS : "contains"
    LESSONS ||--o{ LESSON_PROGRESS : "tracked by"
    CEFR_LEVELS ||--o{ GRAMMAR_TOPICS : "groups"
    CEFR_LEVELS ||--o{ VOCABULARY : "groups"
    VOCABULARY ||--o{ STUDENT_VOCABULARY : "learned as"
    STUDENT_VOCABULARY ||--o{ VOCABULARY_REVIEWS : "reviewed in"
    CONVERSATIONS ||--o{ CONVERSATION_MESSAGES : "contains"
    QUIZ_ATTEMPTS ||--o{ QUIZ_QUESTIONS : "contains"
    QUIZ_QUESTIONS ||--|| QUIZ_ANSWERS : "answered by"
    QUIZ_ATTEMPTS ||--o{ QUIZ_ANSWERS : "aggregates"

    AUTH_USERS {
        uuid id PK
        text email
    }

    PROFILES {
        uuid id PK_FK
        text email
        text full_name
        text role
        bool onboarding_completed
        timestamptz created_at
    }

    STUDENT_PREFERENCES {
        uuid user_id PK_FK
        text native_language
        text current_level_code FK
        text target_level_code FK
        text learning_goal
        smallint daily_minutes
        text explanation_language
    }

    CEFR_LEVELS {
        text code PK
        text name
        smallint sort_order
        bool is_active
    }

    MODULES {
        uuid id PK
        text level_code FK
        smallint module_number
        text title
        bool is_published
    }

    LESSONS {
        uuid id PK
        uuid module_id FK
        text slug
        text lesson_type
        jsonb content
        bool is_published
    }

    LESSON_PROGRESS {
        uuid id PK
        uuid user_id FK
        uuid lesson_id FK
        text status
        smallint score
        timestamptz completed_at
    }

    GRAMMAR_TOPICS {
        uuid id PK
        text level_code FK
        text slug
        text title
        jsonb key_points
        bool is_published
    }

    VOCABULARY {
        uuid id PK
        text level_code FK
        text category
        text german_word
        text article
        text english_meaning
        text urdu_meaning
        bool is_published
    }

    STUDENT_VOCABULARY {
        uuid id PK
        uuid user_id FK
        uuid vocabulary_id FK
        text status
        bool is_favorite
        numeric ease_factor
        int interval_days
        timestamptz due_at
    }

    VOCABULARY_REVIEWS {
        uuid id PK
        uuid student_vocabulary_id FK
        uuid user_id FK
        smallint quality
        int interval_days_after
        numeric ease_factor_after
    }

    CONVERSATIONS {
        uuid id PK
        uuid user_id FK
        text conversation_type
        text level_code FK
        text title
        text summary
    }

    CONVERSATION_MESSAGES {
        uuid id PK
        uuid conversation_id FK
        uuid user_id FK
        text role
        text content
        jsonb corrections
    }

    QUIZ_ATTEMPTS {
        uuid id PK
        uuid user_id FK
        text level_code FK
        text quiz_type
        numeric score_percent
        text status
    }

    QUIZ_QUESTIONS {
        uuid id PK
        uuid attempt_id FK
        uuid user_id FK
        text question_type
        text prompt
        jsonb options
        text correct_answer
    }

    QUIZ_ANSWERS {
        uuid id PK
        uuid question_id FK
        uuid attempt_id FK
        uuid user_id FK
        text answer_text
        bool is_correct
        numeric points_earned
    }

    WRITING_SUBMISSIONS {
        uuid id PK
        uuid user_id FK
        text level_code FK
        text task_type
        text content
        jsonb ai_feedback
        smallint score
    }

    SPEAKING_ATTEMPTS {
        uuid id PK
        uuid user_id FK
        text level_code FK
        text prompt_text
        text transcript
        jsonb grammar_feedback
        numeric pronunciation_score
    }

    LISTENING_ATTEMPTS {
        uuid id PK
        uuid user_id FK
        text level_code FK
        text exercise_title
        jsonb questions
        jsonb answers
        numeric score_percent
    }

    READING_ATTEMPTS {
        uuid id PK
        uuid user_id FK
        text level_code FK
        text passage_title
        jsonb questions
        jsonb answers
        numeric score_percent
    }

    LEARNING_STREAKS {
        uuid user_id PK_FK
        int current_streak
        int longest_streak
        date last_activity_date
    }

    DAILY_ACTIVITY {
        uuid id PK
        uuid user_id FK
        date activity_date
        smallint minutes_spent
        int xp
    }

    ACHIEVEMENTS {
        uuid id PK
        uuid user_id FK
        text code
        text title
        timestamptz earned_at
    }
```

### 5.2 Table responsibilities

| Group | Tables | Notes |
|---|---|---|
| Identity | `profiles`, `student_preferences`, `learning_streaks` | auto-created by `on_auth_user_created` |
| Curriculum | `cefr_levels`, `modules`, `lessons`, `grammar_topics`, `vocabulary` | seeded, read-only for students |
| Learning records | `lesson_progress`, `student_vocabulary`, `vocabulary_reviews` | SM-2 state + review log |
| AI activity | `conversations`, `conversation_messages`, `writing_submissions`, `speaking_attempts` | rolling summaries, structured feedback |
| Assessment | `quiz_attempts`, `quiz_questions`, `quiz_answers`, `reading_attempts`, `listening_attempts` | snapshots make history reproducible |
| Engagement | `daily_activity`, `achievements` | streaks, XP, badges |

Design choices:

- **Text + `CHECK` instead of Postgres enums** for statuses: cheaper to evolve,
  no `ALTER TYPE` migrations when a new quiz/task type is added.
- **JSONB for generated content** (lesson sections, quiz options, AI feedback):
  schema-flexible while the outer record stays relational and queryable.
- **Snapshot columns on attempt tables** (passage, transcript, questions) so a
  later curriculum or model change never rewrites a student's history.
- **Trigram indexes** on vocabulary for fast search without a vector database.
- **Parent-ownership policies** prevent cross-user rows even if an ID leaks.

---

## 6. LangChain integration strategy

### 6.1 Package approach

Depend on **`langchain-core` + `langchain-groq` only**. LCEL primitives
(`ChatPromptTemplate`, `Runnable`, `.with_retry()`, `.with_structured_output()`)
live in `langchain-core`, and `langchain-groq` supplies `ChatGroq`. This avoids
the heavyweight `langchain` umbrella, agent frameworks and community packages —
smaller image, fewer breakages, predictable educational behaviour.

### 6.2 Chain pattern

```python
# backend/ai/chains/writing.py  (Phase 7)
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from backend.ai.schemas.writing import WritingEvaluation
from backend.ai.prompts import load_prompt

def build_writing_chain(settings) -> Runnable:
    llm = ChatGroq(
        api_key=settings.require_groq(),
        model=settings.groq_model,
        temperature=0.2,
        max_tokens=settings.llm_max_tokens,
        timeout=settings.llm_timeout_seconds,
    ).with_retry(stop_after_attempt=settings.llm_max_retries + 1)

    prompt = ChatPromptTemplate.from_messages([
        ("system", load_prompt("writing_evaluation/system")),
        ("human", load_prompt("writing_evaluation/user")),
    ])

    return prompt | llm.with_structured_output(WritingEvaluation)
```

Every chain follows the same contract:

1. **Typed input** — level, explanation language, task, student text, optional
   compact student context.
2. **Prompt file** in `backend/ai/prompts/<feature>/` (system + user templates).
   No prompt strings inside UI or services.
3. **Pydantic output schema** in `backend/ai/schemas/`.
4. **Validation + one repair attempt** — if parsing/validation fails, re-ask
   once with the validation error, then raise `ContentGenerationError`.
5. **Error mapping** — Groq rate limits → `RateLimitError`, timeouts/5xx →
   `AIError`; the UI degrades gracefully.
6. **Deterministic settings** — low temperature for evaluation/quiz, moderate
   for conversation; no tools, no agents.

### 6.3 The nine chains

| # | Chain | Input | Structured output | Persisted to |
|---|---|---|---|---|
| 1 | Grammar explanation | level, topic, language, follow-up | 13-section lesson + quiz | session cache (optional) |
| 2 | Vocabulary generation | level, category, count | word list with article/plural/Urdu/example | `vocabulary` (seeded/admin only) |
| 3 | Conversation tutor | level, scenario, compact history, student message | reply, translation, corrections[], follow-up | `conversations`, `conversation_messages` |
| 4 | Writing evaluation | level, task, text | corrected text, mistakes[], improved text, vocab tips, CEFR estimate | `writing_submissions` |
| 5 | Quiz generation | level, category, type, count | questions with answers + explanations | `quiz_attempts`, `quiz_questions` |
| 6 | Reading exercise | level, theme, question count | passage, glossary, MC/TF questions | `reading_attempts` (on submit) |
| 7 | Listening exercise | level, theme, question count | transcript, questions, TTS script | `listening_attempts` (on submit) |
| 8 | Recommendation | profile, progress, weak topics, streak | 3 prioritised next actions | not persisted (derived) |
| 9 | Answer evaluation | level, question, rubric, answer | verdict, score, feedback | `quiz_answers.ai_feedback` |

### 6.4 Context and token budget

The tutor never receives the whole chat history. Per turn it gets:

- student profile block (level, goal, explanation language) — ~120 tokens;
- rolling conversation summary stored in `conversations.summary` — ≤ 250 tokens,
  regenerated every 12 messages by the conversation chain;
- the last 6 messages verbatim — ≤ 600 tokens;
- weak-topic list derived from SQL aggregates over `quiz_answers` /
  `writing_submissions` — ≤ 100 tokens.

Retrieval is SQL-based in the MVP (deterministic, cheap, no embeddings). A
pgvector-based retrieval layer can be added later behind the same service
interface for richer curriculum context.

---

## 7. A1 and A2 curriculum organisation

### 7.1 Source of truth

Curriculum lives in **both** places, with a one-way flow:

```text
curriculum/a1/*.json  ──►  scripts/build_seed_sql.py  ──►  database/seeds/a1.sql
curriculum/a2/*.json  ──►                                database/seeds/a2.sql
                                                              │
                                          Supabase SQL editor ▼
                                     modules / lessons / vocabulary
```

JSON files are reviewed in Git; SQL seeds are what reach the database. The
deployed app only reads (RLS-protected). No runtime service-role key is needed.

### 7.2 Level model

| Level code | Meaning | Curriculum used |
|---|---|---|
| `absolute_beginner` | no prior German | A1 from Module 1 |
| `A1` | beginner | A1, with optional diagnostic |
| `A2` | elementary | A2, A1 review available on demand |

Adding B1 later = seed rows with `level_code = 'B1'` + new JSON files + one row
in `cefr_levels`; no schema or UI fork required.

### 7.3 Modules

| Level | Module | Focus |
|---|---|---|
| A1 | 1 German Fundamentals | alphabet, pronunciation, greetings, numbers, dates, countries |
| A1 | 2 Basic Grammar | pronouns, `sein`/`haben`, regular/irregular verbs, questions, articles |
| A1 | 3 Nouns and Articles | gender, `ein/eine`, plurals, nominative, possessives, `kein` |
| A1 | 4 Sentence Formation | word order, negation, accusative, modal verbs, separable verbs |
| A1 | 5 Everyday German | family, food, shopping, restaurant, time, routine, hobbies, transport, weather, home |
| A1 | 6 Basic Communication | introductions, directions, ordering, shopping, family, hobbies, appointments |
| A1 | 7 A1 Practice | mixed exercises, reading/listening, writing, speaking, mock exam |
| A2 | 1 Grammar Development | dative, accusative vs dative, two-way prepositions, reflexive verbs |
| A2 | 2 Verb Tenses | Perfekt, `haben` vs `sein`, participles, Präteritum, future |
| A2 | 3 Sentence Structures | subordinate clauses, `weil/dass/wenn`, connectors, relative intro |
| A2 | 4 Advanced Everyday Grammar | comparative/superlative, adjective endings, imperative, prepositions |
| A2 | 5 A2 Vocabulary | education, work, travel, health, housing, appointments, technology |
| A2 | 6 Communication Skills | past experiences, holidays, plans, doctor, renting, workplace, emails |
| A2 | 7 A2 Examination Preparation | grammar/vocab tests, reading/listening, writing, speaking, mock exam |

### 7.4 Lesson content contract (`lessons.content` JSONB)

```json
{
  "objectives": ["..."],
  "explanation": {"en": "...", "ur": "..."},
  "rules": [{"title": "...", "detail_en": "...", "detail_ur": "..."}],
  "structure": "Subject + conjugated verb + ...",
  "examples": [{"de": "...", "en": "...", "ur": "...", "kind": "positive"}],
  "common_mistakes": [{"wrong": "...", "right": "...", "why_en": "...", "why_ur": "..."}],
  "exercises": [{"type": "fill_blank", "prompt": "...", "answer": "...", "explanation": "..."}],
  "summary_en": "...",
  "summary_ur": "..."
}
```

The Grammar Academy can render authored content **and** generate the same shape
with the Grammar chain, so the UI has a single contract for both.

---

## 8. External APIs, limits and cost

| Service | Use | Free tier reality | Paid trigger |
|---|---|---|---|
| **Supabase** | Postgres, Auth, RLS | 500 MB DB, 50k MAU, project pauses after ~1 week inactivity | storage/egress growth, PITR |
| **Groq** | GPT-OSS 120B + 20B | free tier with per-minute and daily token limits; model availability changes | higher RPM/TPM, larger volumes |
| **Groq Whisper** | Speech-to-text (`whisper-large-v3-turbo`) | same Groq key; free-tier audio limits | heavy speaking usage |
| **edge-tts** | German neural TTS | free, no key, unofficial Microsoft endpoint, **no SLA** | switch to Azure/ElevenLabs |
| **gTTS** | TTS fallback | free, unofficial Google endpoint | same |
| **Azure Speech** (optional) | phoneme-level pronunciation assessment | F0: limited audio hours/month | more hours, SLA |

Mitigations: provider interfaces with fallbacks (edge-tts → gTTS), TTS audio
cached in memory for the session, STT/TTS/pronunciation kept separate, explicit
rate-limit errors, and no paid dependency required for the core flow.

---

## 9. Streamlit application design

### 9.1 Navigation

`app.py` owns the auth gate and `st.navigation`; `views/*.py` each expose a
`render()` function. The screens deliberately live outside Streamlit's special
`pages/` directory: a `pages/` folder activates the automatic multipage sidebar,
which renders links to every screen before the auth gate runs. Instead,
`backend/ui/navigation.py` imports each screen and builds grouped navigation,
and `client.showSidebarNavigation = true` keeps that grouped menu visible after
sign-in. Login/registration and onboarding are pre-navigation screens rendered
directly by `app.py` (Phase 2), so the 17 required screens are 15 authenticated
pages plus these two flows.

| Group | Pages |
|---|---|
| Start | Dashboard, My Learning Path |
| Courses | A1 German, A2 German |
| Skills | Grammar Academy, Vocabulary Trainer, AI Conversation, Speaking, Listening, Reading, Writing |
| Assess | Quizzes and Tests |
| Support | AI Personal Tutor, My Progress, Profile and Settings |

### 9.2 Session state contract

| Key | Contents |
|---|---|
| `auth` | access token, refresh token, expiry, user id |
| `profile` | profiles row |
| `preferences` | student_preferences row |
| `flash` | one-shot success/error messages |
| `ui` | selected level, selected module, widget-only state |
| `health_checks` | last connectivity result (Phase 1 only) |

User-scoped Supabase clients are created per request from the JWT; only the
anonymous client used for auth is cached with `st.cache_resource`.

### 9.3 UX conventions

- Every long AI/audio call is wrapped in `st.spinner` with a concrete message.
- Errors surface as friendly `st.error` messages from `GermanAIError.user_message`;
  technical detail goes to logs only.
- AI writing/CEFR feedback carries a visible "AI estimate, not an official
  examination result" disclaimer.
- Mobile-friendly single-column layouts at ≤760 px; native widgets first.
- Loading, empty and error states are designed for every data-driven page.

### 9.4 Deployment compatibility

- No filesystem persistence, no background threads, no ngrok.
- Python 3.12 pinned via `runtime.txt`; all packages support 3.11+.
- `requirements.txt` is fully pinned; `requirements-dev.txt` only for local/CI.
- Secrets read from Streamlit secrets first, then environment/`.env`.
- Audio kept in memory; large uploads rejected before processing.

---

## 10. Testing and quality assurance

| Layer | Approach |
|---|---|
| Config | unit tests for URL/key validation, secret masking, precedence |
| Supabase access | mocked SDK factory; token scoping asserted |
| SQL schema/RLS | static migration guards; live REST checks documented in `database/README.md` |
| Chains | mocked LLM/structured outputs; prompt/input contract tests |
| AI output validation | Pydantic fixtures for valid + malformed responses; repair-retry path |
| Quiz scoring | pure-Python scorer tests, partial credit, open-ended AI fallback |
| SM-2 | deterministic interval/ease-factor tests across quality grades 0–5 |
| Progress/streaks | date-boundary and timezone tests |
| Audio | duration/size/format validation; provider error mapping |
| UI smoke | `streamlit run app.py` health check in CI/local Phase checks |

CI (`.github/workflows/ci.yml`) runs the full suite on Python 3.12 for every
push/PR. Tests never call external APIs unless an explicit integration marker is
set.

---

## 11. Target project structure

```text
GermanAI/
├── app.py                      # entrypoint, auth gate, router
├── config.py                   # validated settings + secrets bridge
├── requirements.txt
├── requirements-dev.txt
├── runtime.txt
├── pyproject.toml
├── .env.example
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml.example
├── README.md
├── docs/
│   └── ARCHITECTURE.md
├── assets/
│   └── styles/main.css
├── views/                      # Phase 2–9
│   ├── dashboard.py
│   ├── learning_path.py
│   ├── a1_learning.py
│   ├── a2_learning.py
│   ├── grammar.py
│   ├── vocabulary.py
│   ├── conversation.py
│   ├── speaking.py
│   ├── listening.py
│   ├── reading.py
│   ├── writing.py
│   ├── quizzes.py
│   ├── tutor.py
│   ├── progress.py
│   └── settings.py
├── backend/
│   ├── auth/                   # Phase 2
│   ├── ai/
│   │   ├── llm.py              # Phase 6
│   │   ├── chains/             # Phase 6–7
│   │   ├── prompts/            # Phase 6–7
│   │   └── schemas/            # Phase 6–7
│   ├── database/
│   │   ├── supabase_client.py  # Phase 1 ✅
│   │   └── repositories/       # Phase 2+
│   ├── audio/                  # Phase 8
│   ├── services/               # Phase 2–9
│   ├── ui/                     # theme + components
│   └── utils/                  # errors, logging, validation
├── curriculum/
│   ├── a1/                     # Phase 4
│   └── a2/                     # Phase 5
├── database/
│   ├── migrations/             # Phase 1 ✅
│   │   ├── 0001_initial_schema.sql
│   │   └── 0002_rls_policies.sql
│   └── seeds/                  # Phase 4–5
├── scripts/
│   ├── check_connections.py    # Phase 1 ✅
│   └── build_seed_sql.py       # Phase 4
└── tests/
    ├── conftest.py
    ├── test_config.py
    ├── test_health.py
    ├── test_migrations.py
    └── test_supabase_client.py
```

---

## 12. Development roadmap

| Phase | Deliverables | Exit criteria |
|---|---|---|
| **1. Foundation** ✅ | structure, pinned deps, config, Supabase client, 22-table schema + RLS, health checks, tests, theme | tests green, connection checker works, migrations apply |
| **2. Authentication** | sign up/in/out, reset, profile, onboarding, auth guard, routers | new user → profile + preferences row; RLS verified with two accounts |
| **3. Dashboard** | sidebar navigation, dashboard metrics, learning path shell, goal widget | authenticated navigation with no page errors |
| **4. A1 curriculum** | A1 JSON → seeds, modules/lessons, grammar topics, vocabulary, exercises | A1 modules browsable, progress persisted |
| **5. A2 curriculum** | A2 JSON → seeds, same contracts | A2 modules browsable, A1/A2 isolation verified |
| **6. LangChain + Groq** | LLM factory, schemas, 9 chains, prompts, retries | mocked + live grammar/conversation/writing calls validated |
| **7. Interactive learning** | conversation partner, writing evaluator, reading, listening, quizzes | end-to-end practice sessions persisted |
| **8. Audio** | STT, TTS, speaking practice, optional pronunciation provider | recording → transcript → feedback works on Cloud |
| **9. Progress** | streaks, daily activity, achievements, analytics, recommendation chain | dashboard metrics match DB aggregates |
| **10. Deployment** | CI, README/deploy docs, secrets, production hardening | public Streamlit Cloud app passes smoke checklist |

Each phase ends with tests, a migration/seed update if needed, and a short
hand-off note. No phase starts before the previous one is verified.

---

## 13. Complexity and implementation priorities

| Workstream | Complexity | Effort (senior dev) | Priority | Main risk |
|---|---|---|---|---|
| Foundation + schema/RLS | Medium | 2–3 days (done) | P0 | RLS policy mistakes |
| Auth + onboarding | Medium | 2–3 days | P0 | token refresh edge cases |
| A1/A2 curriculum content | High (content-heavy) | 6–8 days | P0 | content quality/accuracy |
| Grammar + vocabulary UI | Medium | 3–4 days | P0 | SM-2 correctness |
| LangChain core + schemas | Medium | 3–4 days | P0 | structured-output reliability |
| Conversation + writing | Medium | 3–4 days | P1 | latency, correction quality |
| Reading/listening/quizzes | Medium | 4–5 days | P1 | deterministic scoring |
| Audio STT/TTS | Medium | 2–3 days | P1 | provider limits |
| Progress/streaks/recs | Low–Medium | 3–4 days | P2 | timezone logic |
| Deployment/hardening | Low–Medium | 2 days | P0 | free-tier limits |

**Overall:** medium-high complexity, roughly **30–38 senior dev-days** for the
full MVP, front-loaded on curriculum authoring and prompt/schema quality.

### Priority order

1. Secure auth + RLS (a data leak is the only unrecoverable failure).
2. Curriculum model and A1 content (the product's core value).
3. Grammar/vocabulary practice with deterministic scoring.
4. AI chains with validated outputs (writing, conversation, tutor).
5. Audio and pronunciation.
6. Analytics, streaks, recommendations.
7. Polish, performance, deployment.

---

## 14. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Groq model deprecation / rate limits | model IDs in config, fast-model fallback, friendly rate-limit errors |
| Structured output drift | Pydantic validation + one repair retry + feature-level fallback |
| Curriculum content errors | authored/reviewed JSON, no automatic publishing, `is_published` gate |
| RLS misconfiguration | default-deny grants, parent-ownership policies, two-account verification |
| Streamlit rerun state loss | all durable state in Supabase; session only for tokens/UI |
| TTS provider instability | provider abstraction, edge-tts → gTTS fallback, in-memory cache |
| Free-tier project pausing | health checks, clear admin troubleshooting, wake instructions |
| Token cost growth | compact context, summaries, bounded outputs, per-feature max tokens |
| AI overclaiming exam accuracy | explicit disclaimers; "estimate" language in UI and prompts |
