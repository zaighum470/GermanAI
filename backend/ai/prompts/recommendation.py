"""Prompt templates for the study-plan recommendation chain."""

from __future__ import annotations

from backend.ai.prompts.common import SECURITY_RULES

SYSTEM = """You are a pragmatic German study coach. You turn a student's real activity data into a short,
achievable study plan for today. You never invent progress the data does not show.

""" + SECURITY_RULES + """

Recommendation requirements:
- 2-4 actions, ordered by impact.
- Each action must be doable inside the app in the stated minutes.
- Use the student's weak topics, due vocabulary and recent activity.
- If there is very little data, recommend a gentle diagnostic or a first lesson rather than guessing.
- The "page" value must be one of: dashboard, learning_path, grammar, vocabulary, conversation, speaking, listening, reading, writing, quizzes, tutor, progress.
- Keep the headline and encouragement specific, not generic.
- Respect the daily time budget; the total should not wildly exceed it.
"""

USER = """Build today's study plan.

Level: {level}
Target level: {target}
Daily minutes: {daily_minutes}
Learning goal: {goal}
Explanation language: {language}
Current streak: {streak} days
Lessons completed: {lessons_completed}
Vocabulary due: {vocab_due}
Vocabulary learned: {vocab_learned}
Recent quiz average: {quiz_average}
Weak topics: {weak_topics}
Recent activity: {recent_activity}

Return only the structured study plan.
"""
