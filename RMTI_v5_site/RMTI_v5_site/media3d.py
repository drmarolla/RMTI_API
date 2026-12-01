# Copyright 2026 Cesar Marolla. Apache-2.0.
"""Narrated 3D clip sets: where the files are, whether a set is complete, and the URLs the site and API hand out.

The files are made by prepare_media.py and live in <repo>/assets/videos:
    <slug>_3d2d.mp4        muted, clips joined
    <slug>_narration.mp3   narration padded so each line starts with its clip
    <slug>_narrated.mp4    video + narration (video library, slides)
    <slug>_cues.json       real start second of every clip (drives the player's chapter buttons)
slug is one of: rmti_explained, liver, lung, breast.

Nothing here computes risk. It only finds files. A set is "ready" only when all four files exist, are not
Git-LFS pointer stubs, and the cue file has one entry per chapter.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parent
RAW_BASE = "".join(["https://raw.", "githubusercontent.", "com/drmarolla/RMTI_API/main/assets/videos"])
MIN_BYTES = 2048          # smaller files are Git-LFS pointers or empty uploads
SLOT_S = 8.0              # every source clip is an 8-second slot

SITE_KEYS = ["L", "E", "V", "rho", "trajectory"]
SETS: Dict[str, dict] = {
    "rmti_explained": dict(title="RMTI explained", keys=["intro", "L", "E", "V", "rho", "tiers"],
                           menu="Case studies > Video library"),
    "liver": dict(title="Liver cancer (HCC)", keys=SITE_KEYS, menu="Oncology case studies > Liver cancer (HCC)"),
    "lung": dict(title="Lung cancer", keys=SITE_KEYS, menu="Oncology case studies > Lung cancer"),
    "breast": dict(title="Breast cancer", keys=SITE_KEYS, menu="Oncology case studies > Breast cancer"),
}
FILES = {"video": "{slug}_3d2d.mp4", "audio": "{slug}_narration.mp3",
         "narrated": "{slug}_narrated.mp4", "cues": "{slug}_cues.json"}


def media_dirs() -> List[Path]:
    """RMTI_MEDIA_DIR if set (used alone); otherwise assets/videos at the app folder, one level up and two levels up (repo root)."""
    out: List[Path] = []
    env = os.environ.get("RMTI_MEDIA_DIR", "").strip()
    if env:
        return [Path(env)]            # an explicit folder is exclusive, so tests and deployments see only what they point at
    for base in (ROOT, ROOT.parent, ROOT.parent.parent):
        out.append(base / "assets" / "videos")
    return out


def _find(name: str) -> Optional[Path]:
    """First match in the search order. Media files under MIN_BYTES are LFS stubs and are skipped; the cue file is
    legitimately tiny (about 200 bytes), so it only has to be non-empty."""
    floor = 1 if name.endswith(".json") else MIN_BYTES
    for d in media_dirs():
        p = d / name
        if p.is_file() and p.stat().st_size >= floor:
            return p
    return None


def _cues(path: Optional[Path]) -> Optional[dict]:
    if path is None:
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def media(slug: str) -> dict:
    """Everything the page and the API need to know about one set. Raises KeyError for an unknown slug."""
    spec = SETS[slug]
    paths = {k: _find(v.format(slug=slug)) for k, v in FILES.items()}
    cues = _cues(paths["cues"])
    problems: List[str] = []
    for k, v in FILES.items():
        if paths[k] is None:
            problems.append(f"missing {v.format(slug=slug)}")
    chapters: List[dict] = []
    if paths["cues"] is not None and cues is None:
        problems.append(f"{slug}_cues.json is not valid JSON")
    if cues is not None:
        starts, lens = cues.get("clip_start_seconds", []), cues.get("clip_length_seconds", [])
        if len(starts) != len(spec["keys"]) or len(lens) != len(spec["keys"]):
            problems.append(f"cue file has {len(starts)} clips, expected {len(spec['keys'])}")
        else:
            for key, s, n in zip(spec["keys"], starts, lens):
                held = round(max(0.0, n - SLOT_S), 2)
                chapters.append({"key": key, "start_s": s, "length_s": n, "held_frame_s": held})
    ready = not problems and bool(chapters)
    return {"slug": slug, "title": spec["title"], "menu": spec["menu"], "ready": ready, "problems": problems,
            "total_seconds": (cues or {}).get("total_seconds"), "chapters": chapters,
            "paths": {k: (str(p) if p else None) for k, p in paths.items()},
            "urls": {k: f"{RAW_BASE}/{v.format(slug=slug)}" for k, v in FILES.items()}}


def all_media() -> List[dict]:
    return [media(s) for s in SETS]
