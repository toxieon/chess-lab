import json
import shutil
import subprocess
from pathlib import Path

import pytest

from render_clip.cli import main

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
def test_smoke_render_and_ffprobe(tmp_path):
    out = tmp_path / "out.mp4"
    rc = main(
        [
            str(EXAMPLES / "sample.pgn"),
            str(EXAMPLES / "commentary.json"),
            "-o",
            str(out),
            "--post",
            str(EXAMPLES / "post.md"),
            "--player",
            "Brandon",
        ]
    )
    assert rc == 0
    assert out.is_file() and out.stat().st_size > 1000

    ffprobe = shutil.which("ffprobe")
    assert ffprobe
    proc = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,r_frame_rate,codec_name",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(out),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    stream = data["streams"][0]
    assert stream["width"] == 1080
    assert stream["height"] == 1920
    assert stream["codec_name"] == "h264"
    assert stream["r_frame_rate"] in ("30/1", "30000/1001")

    audio = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "a",
            "-show_entries",
            "stream=index",
            "-of",
            "json",
            str(out),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    audio_data = json.loads(audio.stdout)
    assert audio_data.get("streams", []) == []