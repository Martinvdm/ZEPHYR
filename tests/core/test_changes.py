"""The change notes in changes/ (tools/apply_changes.py)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from apply_changes import apply, parse  # noqa: E402


def test_every_note_in_the_repository_is_valid() -> None:
    for path in (ROOT / "changes").glob("*.md"):
        if path.name.lower() != "readme.md":
            parse(path.read_text(encoding="utf-8"))


def test_a_note_without_heading_or_with_a_version_is_refused() -> None:
    with pytest.raises(ValueError):
        parse("Just text\n- a line")
    with pytest.raises(ValueError):
        parse("### 0.8.300 — A title\n- a line")
    assert parse("### A title\n- a line\n") == ("A title", "- a line")


def _repo(tmp_path: Path) -> Path:
    (tmp_path / "custom_components" / "zephyr").mkdir(parents=True)
    (tmp_path / "custom_components" / "zephyr" / "manifest.json").write_text('{\n  "domain": "zephyr",\n  "version": "0.8.245"\n}\n')
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n\n## Unreleased\n\n### 0.8.245 — Old\n- old\n")
    (tmp_path / "changes").mkdir()
    return tmp_path


def test_two_notes_become_two_versions(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    (root / "changes" / "a-first.md").write_text("### First change\n- one\n")
    (root / "changes" / "b-second.md").write_text("### Second change\n- two\n")
    (root / "changes" / "README.md").write_text("# not a note\n")
    assert apply(root) == "0.8.247"
    assert json.loads((root / "custom_components" / "zephyr" / "manifest.json").read_text())["version"] == "0.8.247"
    log = (root / "CHANGELOG.md").read_text()
    assert log.index("### 0.8.247 — Second change") < log.index("### 0.8.246 — First change") < log.index("### 0.8.245 — Old")
    assert sorted(p.name for p in (root / "changes").iterdir()) == ["README.md"]
    assert apply(root) is None  # nothing left
