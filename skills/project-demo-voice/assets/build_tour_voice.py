"""Rebuild the local tour audio. Requires Python requests, Node and FFmpeg.

Run python frontend/scripts/build_tour_voice.py --ffmpeg /path/to/ffmpeg
Only presentation copy is sent to the speech provider. Identical lines are cached.
"""
import argparse
import concurrent.futures
import hashlib
import io
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import wave

import requests


ROOT = Path(__file__).resolve().parents[1]
VOICE = "zh-CN-Xiaoxiao:DragonHDFlashLatestNeural"
PLAN = """
import {tourSteps, scheduleTourPage, wholePageHold} from './src/project-tour.js';
import {stageVoice, detailVoice} from './src/project-tour-voice.js';
import {readFileSync} from 'node:fs';
const lengths = JSON.parse(readFileSync(0, 'utf8'));
const pages = tourSteps.slice(1).map(page => {
  const id = page.path.slice(1);
  const shots = scheduleTourPage(page, lengths);
  const intro = shots[0];
  if (stageVoice[id].length !== intro.panel.introduction.stages.length) throw Error(id);
  const lines = intro.cues.filter(c => c.part === 0).map(c => ({
    group: intro.panel.voiceId, text: stageVoice[id][c.stage], start: c.start,
  }));
  for (const s of shots.slice(1)) {
    const i = s.panel.shots.findIndex(d => d.label === s.label);
    const text = detailVoice(s.panel,i);
    if (!text) throw Error('Missing narration: ' + s.panel.id + '/' + s.label);
    lines.push({group:s.panel.id, text, start:s.speak});
  }
  return {id, lines, end:shots.at(-1).end + wholePageHold};
});
console.log(JSON.stringify(pages));
"""


def plan(lengths):
    data = subprocess.run(["node", "--input-type=module", "-e", PLAN], cwd=ROOT,
                          input=json.dumps(lengths).encode(), capture_output=True, check=True)
    return json.loads(data.stdout)


def pcm(data):
    with wave.open(io.BytesIO(data), "rb") as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1, 2, 24000):
            raise ValueError("Unexpected speech format")
        frames = f.readframes(f.getnframes())
        if len(frames) < 12000 or not any(frames):
            raise ValueError("Empty speech response")
        return frames


def synthesize(text, cache):
    key = hashlib.sha256((VOICE + "|" + text).encode()).hexdigest()
    target = cache / (key + ".wav")
    if target.exists():
        pcm(target.read_bytes())
        return target
    for attempt in range(4):
        try:
            response = requests.get("https://tts.smallyoung.cn/v1/audio/speech", params={
                "text": text, "voice": VOICE, "format": "riff-24khz-16bit-mono-pcm",
            }, timeout=(10, 75))
            response.raise_for_status()
            pcm(response.content)
            temp = target.with_suffix(".part")
            temp.write_bytes(response.content)
            temp.replace(target)
            return target
        except (requests.RequestException, ValueError, wave.Error, EOFError) as exc:
            reply = getattr(exc, "response", None)
            status = reply.status_code if reply is not None else 0
            if attempt == 3 or (400 <= status < 500 and status != 429):
                raise
            retry = reply.headers.get("Retry-After", "") if reply is not None else ""
            time.sleep(int(retry) if retry.isdigit() else 2 ** (attempt + 1))


def build(encoder, cache):
    cache.mkdir(parents=True, exist_ok=True)
    pages = plan({})
    texts = list(dict.fromkeys(line["text"] for page in pages for line in page["lines"]))
    files = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        # A bounded queue stops submitting work if the provider is unavailable.
        for offset in range(0, len(texts), 2):
            batch = texts[offset:offset + 2]
            for text, file in zip(batch, pool.map(lambda t: synthesize(t, cache), batch)):
                files[text] = file
            if len(files) % 10 == 0 or len(files) == len(texts):
                print(f"Speech {len(files)}/{len(texts)}", flush=True)
    lengths = {}
    for page in pages:
        for line in page["lines"]:
            size = len(pcm(files[line["text"]].read_bytes()))
            lengths.setdefault(line["group"], []).append(math.ceil(size / 48))
    dest = ROOT / "public/media/project-tour/narration"
    with tempfile.TemporaryDirectory(dir=cache) as temp:
        stage = Path(temp)
        for page in plan(lengths):
            page_audio = bytearray(page["end"] * 48)
            last_end = 0
            for line in page["lines"]:
                samples = pcm(files[line["text"]].read_bytes())
                start = line["start"] * 48
                end = start + len(samples)
                if start < last_end or end > len(page_audio):
                    raise ValueError(f"Speech timing collision on {page['id']}")
                page_audio[start:end] = samples
                last_end = end
            subprocess.run([encoder, "-loglevel", "error", "-f", "s16le", "-ar", "24000",
                            "-ac", "1", "-i", "pipe:0", "-codec:a", "libmp3lame", "-b:a", "64k",
                            str(stage / (page["id"] + ".mp3"))], input=page_audio, check=True)
            print(f"{page['id']}: {len(page['lines'])} cues, {page['end'] / 1000:.1f}s", flush=True)
        dest.mkdir(parents=True, exist_ok=True)
        for track in stage.glob("*.mp3"):
            shutil.copyfile(track, dest / track.name)
        entries = [f"  {json.dumps(k)}: {v}," for k, v in lengths.items()]
        (ROOT / "src/project-tour-voice-lengths.js").write_text(
            "// Generated by scripts/build_tour_voice.py (milliseconds).\n"
            + "export const voiceLengths = {\n" + "\n".join(entries) + "\n};\n", encoding="utf-8")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--ffmpeg", default=os.environ.get("FFMPEG_BINARY") or shutil.which("ffmpeg"))
    args.add_argument("--cache", type=Path, default=Path(tempfile.gettempdir()) / "valorant-tour-voice")
    options = args.parse_args()
    if not options.ffmpeg:
        args.error("Set --ffmpeg to the path of an FFmpeg executable with libmp3lame")
    build(options.ffmpeg, options.cache)
