import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shotpack.core import parse, validate, prompt_pack, shots_json, subtitles_srt

EXAMPLE = (Path(__file__).resolve().parents[1]
           / "examples" / "rooftop-dawn.shotfilm").read_text(encoding="utf-8")


def test_parse_example():
    script = parse(EXAMPLE)
    assert script.title == "Rooftop Dawn"
    assert script.aspect == "9:16"
    assert len(script.scenes) == 1
    assert len(script.shots) == 3
    assert script.total_duration == 13
    assert script.shots[1].dialogue[0][0] == "LAN"


def test_validate_example_ok():
    assert validate(parse(EXAMPLE)) == []


def test_validate_catches_unknown_character_and_speaker():
    bad = EXAMPLE.replace("characters: MINH, LAN",
                          "characters: MINH, GHOST", 1)
    problems = validate(parse(bad))
    assert any("GHOST" in p for p in problems)


def test_validate_catches_missing_duration_and_camera():
    text = ("title: X\n@location ROOM\ndescription: a room\n"
            "scene 1 ROOM\n[shot 1]\naction: Nothing happens.\n")
    problems = validate(parse(text))
    assert any("duration" in p for p in problems)
    assert any("camera" in p for p in problems)


def test_prompt_pack_contains_character_and_clip_name():
    pack = prompt_pack(parse(EXAMPLE), target="veo")
    assert "shot-01.mp4" in pack
    assert "Minh" in pack
    assert "no watermark" in pack


def test_shots_json_timing():
    data = json.loads(shots_json(parse(EXAMPLE)))
    assert data["total_duration"] == 13
    assert data["shots"][1]["start"] == 4
    assert data["shots"][1]["end"] == 9
    assert data["shots"][2]["clip_file"] == "shot-03.mp4"


def test_subtitles_timing():
    srt = subtitles_srt(parse(EXAMPLE))
    assert "00:00:04,000 --> 00:00:06,500" in srt
    assert "Lan: You actually woke up" in srt
