"""Prepare the RMTI 3D videos and narration for GitHub (v2: every clip is FITTED to its narration).

Nothing is uploaded; originals are never changed. For each video set (RMTI explained, liver, lung, breast):
  1. finds the clip and narration files by name, tolerant of spaces/underscores, "cance"/"cancer", "(2)" suffixes;
     if a clip exists twice the newest file wins
  2. removes Flow's own sound from every clip (the stray voices)
  3. FITS each clip to its narration (policy below), so there is no dead air and no cut-off voice
  4. joins the fitted clips into ONE muted MP4, and the narration into ONE MP3 that starts exactly with each clip
  5. writes  <slug>_3d2d.mp4  <slug>_narration.mp3  <slug>_narrated.mp4  <slug>_cues.json  <slug>_fit_report.json

FIT POLICY (need = narration length + 0.5 s tail):
  * video longer than need            -> trim the end of the video to need            (nothing else touched)
  * video shorter than need           -> slow the video, at most 1.20x
                                         then speed the narration, at most 1.10x (pitch kept, barely audible)
                                         then hold the last frame for whatever is still missing
  * a hold longer than 1.0 s is flagged  NEEDS ATTENTION: new footage or a shorter script is the real fix.

Run (Windows PowerShell, ffmpeg installed):
    python prepare_media.py --src "C:\\path\\to\\clips" --out "C:\\path\\to\\RMTI_API\\assets\\videos"
    add --allow-partial to build the sets that are complete and skip the others instead of stopping.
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
TAIL, MAX_SLOW, MAX_NARR, MAX_HOLD = 0.5, 1.20, 1.10, 1.0
W, H, FPS = 1280, 720, 24


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg failed:\n" + " ".join(map(str, cmd)) + "\n" + r.stderr[-1500:])
    return r.stdout


def duration(path):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).strip())


def classify(name):
    low = name.lower()
    m = re.search(r"clip[\s_]*(\d)", low)
    if not m:
        return None
    v = re.search(r"video[\s_]*(\d)", low)
    return (int(v.group(1)) if v else 0), int(m.group(1))     # Video 0 files do not always carry the prefix


def collect(src):
    found = {"mp4": {}, "mp3": {}}
    for p in sorted(Path(src).iterdir()):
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


def plan(v, n):
    """Decide how to fit a video of v seconds to a narration of n seconds. Returns the recipe and the final length."""
    need = n + TAIL
    if v >= need:
        return dict(action="trim", slow=1.0, atempo=1.0, hold=0.0, length=round(need, 3))
    slow = min(MAX_SLOW, need / v)
    vv = v * slow
    atempo = 1.0
    if vv < need:
        atempo = max(1.0, min(MAX_NARR, n / max(vv - TAIL, 0.5)))
    need2 = n / atempo + TAIL
    if vv >= need2:
        return dict(action="stretch" if slow > 1.0001 else "trim", slow=round(slow, 4), atempo=round(atempo, 4), hold=0.0,
                    length=round(need2, 3))
    return dict(action="stretch+hold", slow=round(slow, 4), atempo=round(atempo, 4), hold=round(need2 - vv, 3),
                length=round(vv + (need2 - vv), 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--allow-partial", action="store_true", help="skip sets with missing files instead of stopping")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    found = collect(a.src)

    todo, problems = [], []
    for v, n in EXPECTED.items():
        miss = [f"{ext} video {v} clip {c}" for c in range(1, n + 1) for ext in ("mp4", "mp3") if (v, c) not in found[ext]]
        if miss:
            problems.append((NAMES[v], miss))
        else:
            todo.append(v)
    for slug, miss in problems:
        print(f"[{slug}] INCOMPLETE, missing: " + "; ".join(miss))
    if problems and not a.allow_partial:
        sys.exit("Fix the missing files above, or add --allow-partial to build only the complete sets.")
    if not todo:
        sys.exit("No complete set to build.")

    tmp = Path(tempfile.mkdtemp())
    attention = []
    for v in todo:
        slug, n_clips = NAMES[v], EXPECTED[v]
        vparts, aparts, starts, lens, report = [], [], [], [], []
        t = 0.0
        for c in range(1, n_clips + 1):
            src_v, src_a = found["mp4"][(v, c)], found["mp3"][(v, c)]
            dv, dn = duration(src_v), duration(src_a)
            p = plan(dv, dn)
            d = p["length"]
            vf = f"setpts={p['slow']}*PTS,scale={W}:{H},fps={FPS}"
            if p["hold"] > 0:
                vf += f",tpad=stop_mode=clone:stop_duration={p['hold'] + 0.1:.3f}"
            vp = tmp / f"v{v}c{c}.mp4"
            run(["ffmpeg", "-y", "-i", src_v, "-an", "-vf", vf, "-t", f"{d:.3f}", "-c:v", "libx264", "-crf", "23",
                 "-preset", "medium", "-pix_fmt", "yuv420p", "-r", FPS, vp])
            ap_ = tmp / f"a{v}c{c}.wav"
            af = (f"atempo={p['atempo']},apad=whole_dur={d:.3f},atrim=0:{d:.3f},"
                  f"afade=t=in:d=0.02,afade=t=out:st={d - 0.06:.3f}:d=0.05")
            run(["ffmpeg", "-y", "-i", src_a, "-af", af, "-ar", "44100", "-ac", "1", ap_])
            real = duration(vp)
            starts.append(round(t, 2)); lens.append(round(real, 2)); t += real
            vparts.append(vp); aparts.append(ap_)
            flag = "NEEDS ATTENTION" if p["hold"] > MAX_HOLD else ""
            report.append(dict(clip=c, video_s=round(dv, 2), narration_s=round(dn, 2), final_s=round(real, 2),
                               **{k: p[k] for k in ("action", "slow", "atempo", "hold")}, flag=flag))
            if flag:
                attention.append(f"{slug} clip {c}: {dv:.1f} s of footage for {dn:.1f} s of narration, "
                                 f"{p['hold']:.1f} s frozen. Needs new footage or a shorter script.")
        lst = tmp / f"v{v}.txt"
        lst.write_text("".join(f"file '{q.as_posix()}'\n" for q in vparts))
        vid = out / f"{slug}_3d2d.mp4"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", vid])
        alst = tmp / f"a{v}.txt"
        alst.write_text("".join(f"file '{q.as_posix()}'\n" for q in aparts))
        mp3 = out / f"{slug}_narration.mp3"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", alst, "-c:a", "libmp3lame", "-q:a", "4", mp3])
        nar = out / f"{slug}_narrated.mp4"
        run(["ffmpeg", "-y", "-i", vid, "-i", mp3, "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
             "-movflags", "+faststart", nar])
        (out / f"{slug}_cues.json").write_text(json.dumps(
            {"clip_start_seconds": starts, "clip_length_seconds": lens, "total_seconds": round(t, 2)}, indent=2))
        (out / f"{slug}_fit_report.json").write_text(json.dumps(report, indent=2))
        print(f"\n{slug}: {n_clips} clips, {t:.1f} s, muted loop {vid.stat().st_size / 1e6:.1f} MB")
        print("  clip  video  narr  ->final  action          slow  voice  hold")
        for r in report:
            print(f"  {r['clip']:>4}  {r['video_s']:>5.2f} {r['narration_s']:>5.2f}  {r['final_s']:>6.2f}  {r['action']:<14} "
                  f"{r['slow']:<5} {r['atempo']:<5}  {r['hold']:<4} {r['flag']}")
    if attention:
        print("\nNEEDS ATTENTION:\n  " + "\n  ".join(attention))
    print("\nDone. Files are in", out)


if __name__ == "__main__":
    main()
