"""Prepare the RMTI videos and narration for GitHub.

What it does (nothing is uploaded; originals are never changed):
  1. Finds your clip files by name (Video 0..3, Clip 1..6), newest file wins if a clip exists twice.
  2. Removes Flow's own sound from every clip (this deletes the stray voices).
  3. Joins the clips of each video into ONE muted MP4:   rmti_explained_3d2d.mp4, liver_3d2d.mp4, lung_3d2d.mp4, breast_3d2d.mp4
  4. Joins the narration of each video into ONE MP3, padded so each line starts exactly when its clip starts.
  5. Writes <name>_cues.json with the real start second of each clip (used by the website player).
  6. Writes <name>_narrated.mp4 (video + narration) for slides and the video library.

Run (Windows, in PowerShell, ffmpeg installed):
    python prepare_media.py --src "C:\\path\\to\\your\\clips" --out "C:\\path\\to\\RMTI_API\\assets\\videos"
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

NAMES = {0: "rmti_explained", 1: "liver", 2: "lung", 3: "breast"}
EXPECTED = {0: 6, 1: 5, 2: 5, 3: 5}
FACTOR_AT = {0: ["L", "E", "V", "rho", "tiers"], 1: ["L", "E", "V", "rho", "trajectory"]}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg failed:\n" + " ".join(map(str, cmd)) + "\n" + r.stderr[-1500:])
    return r.stdout


def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(out.strip())


def classify(name):
    low = name.lower()
    m = re.search(r"clip\s*(\d)", low)
    if not m:
        return None
    clip = int(m.group(1))
    v = re.search(r"video\s*(\d)", low)
    video = int(v.group(1)) if v else 0          # Video 0 files do not always carry the prefix
    return video, clip


def collect(src):
    found = {"mp4": {}, "mp3": {}}
    for p in Path(src).iterdir():
        ext = p.suffix.lower().lstrip(".")
        if ext not in found:
            continue
        key = classify(p.name)
        if key is None or key[0] not in NAMES:
            print("skipped (name not recognised):", p.name)
            continue
        old = found[ext].get(key)
        if old is None or p.stat().st_mtime > old.stat().st_mtime:   # newest wins
            found[ext][key] = p
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    found = collect(a.src)
    problems = []
    for v, n in EXPECTED.items():
        for c in range(1, n + 1):
            for ext in ("mp4", "mp3"):
                if (v, c) not in found[ext]:
                    problems.append(f"missing {ext}: video {v} clip {c}")
    if problems:
        print("\n".join(problems))
        sys.exit("Fix the missing files above, then run again.")
    tmp = Path(tempfile.mkdtemp())
    for v, n in EXPECTED.items():
        slug = NAMES[v]
        parts, starts, lens, audio_parts = [], [], [], []
        t = 0.0
        for c in range(1, n + 1):
            src_v = found["mp4"][(v, c)]
            norm = tmp / f"v{v}c{c}.mp4"
            run(["ffmpeg", "-y", "-i", str(src_v), "-an", "-vf", "scale=1280:720,fps=24", "-c:v", "libx264",
                 "-crf", "26", "-preset", "slow", "-pix_fmt", "yuv420p", str(norm)])
            d = duration(norm)
            na = duration(found["mp3"][(v, c)])
            if na + 0.25 > d + 0.05:        # narration longer than the clip: hold the last frame instead of cutting the voice
                ext = tmp / f"v{v}c{c}x.mp4"
                run(["ffmpeg", "-y", "-i", str(norm), "-vf", f"tpad=stop_mode=clone:stop_duration={na + 0.25 - d:.3f}",
                     "-c:v", "libx264", "-crf", "26", "-preset", "slow", "-pix_fmt", "yuv420p", str(ext)])
                print(f"  video {v} clip {c}: clip {d:.1f} s is shorter than its narration {na:.1f} s, last frame held")
                norm, d = ext, duration(ext)
            starts.append(round(t, 2))
            lens.append(round(d, 2))
            t += d
            parts.append(norm)
            # narration padded or trimmed to the clip length so it starts with the clip
            pad = tmp / f"a{v}c{c}.wav"
            run(["ffmpeg", "-y", "-i", str(found["mp3"][(v, c)]), "-af", f"apad=whole_dur={d:.3f},atrim=0:{d:.3f}",
                 "-ar", "44100", "-ac", "1", str(pad)])
            audio_parts.append(pad)
        lst = tmp / f"v{v}.txt"
        lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
        vid = out / f"{slug}_3d2d.mp4"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(vid)])
        alst = tmp / f"a{v}.txt"
        alst.write_text("".join(f"file '{p.as_posix()}'\n" for p in audio_parts))
        mp3 = out / f"{slug}_narration.mp3"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(alst), "-c:a", "libmp3lame", "-q:a", "4", str(mp3)])
        nar = out / f"{slug}_narrated.mp4"
        run(["ffmpeg", "-y", "-i", str(vid), "-i", str(mp3), "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", str(nar)])
        (out / f"{slug}_cues.json").write_text(json.dumps({"clip_start_seconds": starts, "clip_length_seconds": lens,
                                                            "total_seconds": round(t, 2)}, indent=2))
        print(f"{slug}: {n} clips, {t:.1f} s, {vid.stat().st_size / 1e6:.1f} MB muted loop")
    print("Done. Files are in", out)


if __name__ == "__main__":
    main()
