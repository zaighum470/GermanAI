"""Tests for curriculum assets and authoring content."""

from __future__ import annotations

import json
from pathlib import Path

from scripts import curriculum_content

CURRICULUM_DIR = Path(__file__).resolve().parents[1] / "curriculum"


def test_curriculum_integrity():
    summary = curriculum_content.validate()
    assert len(summary) == 4
    assert len(curriculum_content.all_modules()) == 14


def test_runtime_json_assets_exist():
    required_assets = [
        "scenarios.json",
        "speaking_prompts.json",
        "writing_tasks.json",
        "themes.json",
    ]
    for asset in required_assets:
        path = CURRICULUM_DIR / asset
        assert path.exists(), f"Missing required asset: {asset}"
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "A1" in data and "A2" in data


def test_exported_level_modules():
    for level in ("a1", "a2"):
        folder = CURRICULUM_DIR / level
        assert folder.exists()
        modules = list(folder.glob("module_*.json"))
        assert len(modules) == 7
        vocab = folder / f"vocabulary_{level}.json"
        grammar = folder / f"grammar_{level}.json"
        assert vocab.exists()
        assert grammar.exists()
