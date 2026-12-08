import json

import pytest

from render_clip.commentary import load_commentary


def test_load_valid(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(
        json.dumps([{"ply": 1, "text": "hi", "tone": "hype"}]),
        encoding="utf-8",
    )
    entries = load_commentary(path)
    assert entries[0].tone == "hype"


def test_rejects_duplicate_ply(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(
        json.dumps(
            [
                {"ply": 1, "text": "a"},
                {"ply": 1, "text": "b"},
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="duplicate"):
        load_commentary(path)


def test_unknown_tone_neutral(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(
        json.dumps([{"ply": 3, "text": "ok", "tone": "mystery"}]),
        encoding="utf-8",
    )
    entries = load_commentary(path)
    assert entries[0].tone == "neutral"