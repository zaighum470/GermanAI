"""Builders shared by the authored A1/A2 curriculum files."""

from __future__ import annotations

from typing import Any


def lesson(
    slug: str,
    title: str,
    lesson_type: str,
    summary: str,
    urdu_topic: str,
    objectives: list[str],
    explanation_en: str,
    structure: str,
    rules: list[tuple[str, str]],
    examples: list[tuple[str, str, str]],
    mistakes: list[tuple[str, str, str]],
    exercises: list[tuple[str, str, str, str]],
    minutes: int = 12,
) -> dict[str, Any]:
    """Create one lesson following the JSONB content contract.

    ``rules`` is ``(title, detail_en)``; ``examples`` is
    ``(german, english, urdu)``; ``mistakes`` is ``(wrong, right, why_en)``;
    ``exercises`` is ``(type, prompt, answer, explanation)``.
    """
    explanation_ur = (
        f"اس سبق میں آپ {urdu_topic} سیکھیں گے۔ "
        "پہلے قاعدہ پڑھیں، پھر مثالیں دیکھیں اور آخر میں مشقیں حل کریں۔"
    )
    return {
        "slug": slug,
        "title": title,
        "lesson_type": lesson_type,
        "summary": summary,
        "estimated_minutes": minutes,
        "content": {
            "objectives": objectives,
            "explanation": {"en": explanation_en, "ur": explanation_ur},
            "structure": structure,
            "rules": [
                {"title": rule_title, "detail_en": detail_en, "detail_ur": ""}
                for rule_title, detail_en in rules
            ],
            "examples": [
                {"de": de, "en": en, "ur": ur, "kind": "positive"}
                for de, en, ur in examples
            ],
            "common_mistakes": [
                {
                    "wrong": item[0],
                    "right": item[1],
                    "why_en": item[2],
                    "why_ur": item[3] if len(item) > 3 else "",
                }
                for item in mistakes
            ],
            "exercises": [
                {
                    "type": exercise_type,
                    "prompt": prompt,
                    "answer": answer,
                    "explanation": explanation,
                }
                for exercise_type, prompt, answer, explanation in exercises
            ],
            "summary_en": summary,
            "summary_ur": f"خلاصہ: {urdu_topic}۔",
        },
    }


def module(
    level_code: str,
    module_number: int,
    title: str,
    description: str,
    focus: str,
    lessons: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "level_code": level_code,
        "module_number": module_number,
        "title": title,
        "description": description,
        "focus": focus,
        "sort_order": module_number,
        "lessons": lessons,
    }


def vocabulary(
    level_code: str,
    category: str,
    rows: list[tuple[str, str | None, str | None, str, str, str, str, str]],
) -> list[dict[str, Any]]:
    """Build vocabulary rows.

    Each row is ``(german, article, plural, part_of_speech, english, urdu,
    example, example_en)``.
    """
    items: list[dict[str, Any]] = []
    for german, article, plural, pos, english, urdu, example, example_en in rows:
        items.append(
            {
                "level_code": level_code,
                "category": category,
                "german_word": german,
                "article": article,
                "plural_form": plural,
                "part_of_speech": pos,
                "english_meaning": english,
                "urdu_meaning": urdu,
                "example_sentence": example,
                "example_translation_en": example_en,
                "example_translation_ur": "",
                "is_published": True,
            }
        )
    return items
