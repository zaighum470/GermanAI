# GermanAI ðŸ‡©ðŸ‡ª

**Your Personal German Language Tutor** â€” an AI-powered learning platform for
CEFR **A1 and A2**, built with Streamlit, LangChain, Groq and Supabase.

Students learn grammar, build vocabulary with spaced repetition, practise
conversation, speaking, listening, reading and writing, take quizzes, and track
progress â€” with explanations in **English**, **Urdu**, or both.

> **Status: All 10 Phases Complete (v1.0.0).**
> Complete A1 + A2 curriculum (56 lessons, 160 vocabulary items, 24 grammar topics),
> 15 authenticated screens, 9 LangChain chains with Pydantic structured output, SM-2
> spaced repetition, Groq Whisper STT + edge-tts TTS, security-definer Postgres RPCs,
> and Row Level Security (RLS) enforcement.
> Architecture details: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## What Works in GermanAI

- âœ… **Complete A1 and A2 Curriculum**: 14 modules, 56 authored lessons with explanations, rules, examples with TTS audio, common mistakes, self-check exercises, and bilingual English/Urdu summaries.
- âœ… **Full Spaced Repetition (SM-2)**: Vocabulary trainer with review queues, interval scheduling, lapse recovery, and audio playback.
- âœ… **AI Conversation Partner**: Scenario role-playing (ordering in cafes, travel, doctor appointments, etc.) with real-time corrections, grammar notes, and bilingual explanations.
- âœ… **Speaking Coach**: Audio recording with Groq Whisper (`whisper-large-v3-turbo`) STT, structured grammar & vocabulary feedback, and optional Azure Speech phoneme pronunciation scoring.
- âœ… **Listening & Reading Skills**: Dynamically generated passages, audio synthesis via edge-tts/gTTS, level-matched glossaries, and comprehension questionnaires.
- âœ… **Writing Evaluation**: Guided writing tasks with character/word counting, CEFR level estimation, mistakes breakdown, and model revisions.
- âœ… **Assessment Engine**: Deterministic grading for multiple-choice, fill-in-the-blank, and true/false questions, plus AI rubric evaluation for open translations and short answers.
- âœ… **Personal AI Tutor**: Context-aware Q&A with conversational memory and quick prompts for immediate explanations.
- âœ… **Adaptive Study Plan & Analytics**: Progress tracking, activity streaks, XP counters, weak-area detection, unlocked achievements, and AI-recommended next study actions.
- âœ… **Security & Privacy by Design**: Zero service-role keys in application code; authenticated student JWT passed directly to Supabase PostgREST client so PostgreSQL RLS policies enforce multi-tenant isolation.

---

## Tech Stack

| Layer | Technology |
|---|---|
| UI | Streamlit 1.68 (`st.navigation`, multi-page architecture) |
| AI Chains | LangChain LCEL (`langchain-core` 1.9, `langchain-groq` 1.2) + Groq (GPT-OSS 120B & 20B) |
| Structured Output | Pydantic v2 schemas across 9 dedicated chains |
| Speech-to-Text | Groq Whisper (`whisper-large-v3-turbo`, German language-targeted) |
| Text-to-Speech | edge-tts (`de-DE-KatjaNeural`) with gTTS fallback |
| Pronunciation (Optional) | Azure Speech Pronunciation Assessment API |
| Database + Auth | Supabase PostgreSQL 17 + Supabase Auth + Row Level Security (RLS) |
| Spaced Repetition | SuperMemo SM-2 algorithm |
| Verification | pytest (52 unit/integration tests) + local PostgreSQL migration harness |

---

## Quick Start

### 1. Requirements

- Python **3.11+** (local development on 3.13; deployable on 3.12)
- A [Supabase](https://supabase.com) project
- A [Groq](https://console.groq.com) API key

### 2. Install

```bash
git clone <your-repo-url> GermanAI
cd GermanAI
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements-dev.txt
```

### 3. Configure

```bash
# Windows
copy .env.example .env
# macOS / Linux
cp .env.example .env
```

Set your credentials in `.env`:

```dotenv
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_ANON_KEY=your-anon-publishable-key
GROQ_API_KEY=gsk_your_key
```

*Note: Use the **anon / publishable** key only. The app automatically detects and rejects service-role or `sb_secret_` keys at startup to guarantee RLS cannot be bypassed.*

### 4. Database Setup & Curriculum Seeding

In your Supabase project **SQL Editor**, execute in order:

1. `database/migrations/0001_initial_schema.sql` (Tables, constraints, auth triggers)
2. `database/migrations/0002_rls_policies.sql` (Row Level Security and least-privilege grants)
3. `database/migrations/0003_learning_functions.sql` (Streak tracking, XP, and achievement RPCs)
4. `database/seeds/a1.sql` (A1 modules, lessons, vocabulary, and grammar topics)
5. `database/seeds/a2.sql` (A2 modules, lessons, vocabulary, and grammar topics)

Curriculum assets can be re-generated or modified via:
```bash
python scripts/curriculum_content.py   # builds JSON assets
python scripts/build_seed_sql.py       # generates database/seeds/a1.sql and a2.sql
```

### 5. Run the Application

```bash
python scripts/check_connections.py
streamlit run app.py
```

Open <http://localhost:8501>. If credentials are not set, a setup screen guides configuration. Once set, create an account, complete your personalized onboarding plan, and begin learning.

### 6. Run the Test Suite

```bash
pytest -q
```
All 57 offline unit and integration tests run in ~5 seconds with zero external network dependencies.

---

## Application Navigation (15 Screens)

| Section | Page | Description |
|---|---|---|
| **Start** | `views/dashboard.py` | Today's study goal, streak tracker, continue lesson button, weekly minutes chart, achievements. |
| | `views/learning_path.py` | Visual CEFR A1 & A2 roadmap, module breakdown, recommended weekly rhythm. |
| **Courses** | `views/a1_course.py` | 7 modules, 28 authored lessons covering beginner German, audio samples, and exercises. |
| | `views/a2_course.py` | 7 modules, 28 authored lessons for elementary German with grammar rules and practice. |
| **Skills** | `views/grammar.py` | 24 authored grammar topics + on-demand AI grammar deep dives with bilingual notes. |
| | `views/vocabulary.py` | Browse 160 authored words, save words, SM-2 flashcard reviews, AI extras. |
| | `views/conversation.py` | Real-world role-play scenarios with automated German replies and inline corrections. |
| | `views/speaking.py` | Voice tasks with Groq Whisper audio transcription, grammar evaluation, pronunciation score. |
| | `views/listening.py` | TTS audio comprehension tasks with multiple-choice/true-false grading and transcripts. |
| | `views/reading.py` | Level-appropriate German reading passages with vocabulary glossaries and comprehension tests. |
| | `views/writing.py` | Guided writing prompts, live word counter, CEFR estimation, and detailed corrections. |
| **Assess** | `views/quizzes.py` | Placement tests, mock exams, fill-in-the-blank, and category-based quizzes with history. |
| **Support** | `views/tutor.py` | Interactive AI personal tutor with persistent session memory and quick level prompts. |
| | `views/progress.py` | Skill analytics, CEFR completion percentages, recent timeline, and AI study plan. |
| | `views/settings.py` | Display name, native language, explanation language (EN/UR/both), password change, health check. |

---

## Security & Architectural Guarantees

1. **Strict Multi-Tenant Isolation**: RLS is enabled on all student tables (`profiles`, `student_preferences`, `learning_streaks`, `daily_activity`, `student_vocabulary`, `conversations`, `messages`, `quiz_attempts`, `quiz_answers`, `writing_submissions`, `speaking_attempts`, `reading_attempts`, `listening_attempts`, `achievements`).
2. **Column-Level Privileges**: Students cannot elevate their own role (`role = 'student'`) or change their registered email address via SQL queries.
3. **No Hardcoded Secrets**: Configuration is strictly parsed from environment variables or Streamlit secrets via Pydantic Settings.
4. **Resilient AI Chains**: 9 LCEL chains with `with_structured_output`, explicit rate limit handling, and automatic single retries upon malformed responses.

---

## Roadmap Status

| Phase | Description | Status |
|---|---|---|
| 1 | Foundation, schema + RLS, config, diagnostics | âœ… Complete |
| 2 | Auth, profiles, onboarding, session refresh & auth guard | âœ… Complete |
| 3 | Dashboard, navigation (`st.navigation`), learning path | âœ… Complete |
| 4 | A1 curriculum: 7 modules, 28 lessons, 80 vocab, 12 grammar topics | âœ… Complete |
| 5 | A2 curriculum: 7 modules, 28 lessons, 80 vocab, 12 grammar topics | âœ… Complete |
| 6 | LangChain + Groq chains: 9 structured chains with Pydantic schemas | âœ… Complete |
| 7 | Conversation, writing, reading, listening, quiz service and UI | âœ… Complete |
| 8 | STT (Groq Whisper), TTS (edge-tts/gTTS), pronunciation assessment | âœ… Complete |
| 9 | Spaced repetition (SM-2), streak RPCs, analytics, AI study plans | âœ… Complete |
| 10 | Testing (57 tests passing), offline verification, deployment docs | âœ… Complete |
