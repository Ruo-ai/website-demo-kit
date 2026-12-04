"""Generate the sample's audio using the toolkit's original tour voice builder."""

import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile


EXAMPLE = Path(__file__).resolve().parent
TOOLKIT = EXAMPLE.parents[1]
sys.path.insert(0, str(TOOLKIT / "skills" / "project-demo-voice" / "assets"))
import build_tour_voice


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ffmpeg", default=os.environ.get("FFMPEG_BINARY") or shutil.which("ffmpeg"))
    parser.add_argument("--cache", type=Path, default=Path(tempfile.gettempdir()) / "website-demo-kit-voice")
    options = parser.parse_args()
    if not options.ffmpeg:
        parser.error("Provide --ffmpeg or install FFmpeg with libmp3lame on PATH.")

    build_tour_voice.ROOT = EXAMPLE
    build_tour_voice.build(options.ffmpeg, options.cache)
