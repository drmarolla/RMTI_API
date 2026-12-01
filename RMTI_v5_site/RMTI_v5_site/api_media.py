# Copyright 2026 Cesar Marolla. Apache-2.0.
"""RMTI API: narrated 3D clip sets.   GET /v1/media   and   GET /v1/media/{slug}

Mounted exactly like api_v1, so it shares the same X-API-Key auth, rate limits and error format:

    from api_media import build_router as build_media_router
    app.include_router(build_media_router(authenticate, ApiError))

Read-only. It reports which files exist and what the cue times are; it never scores anything and stores nothing.
Chapter captions and evidence lines come from content_oncology.py when it is present (liver, lung, breast).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

import media3d

DISCLAIMER = ("Research prototype. Scenario and illustrative values only; not validated, not a medical device, "
              "not for patient-care or emergency decisions.")


_ALIAS = {"trajectory": "R"}      # media clip 5 is the trajectory; content_oncology calls that chapter R


def _captions(slug: str) -> dict:
    """key -> (title, caption, evidence) for the site sets; empty when content_oncology is not installed."""
    try:
        import content_oncology as CO
    except ImportError:
        return {}
    return {k: (t, cap, ev) for k, t, cap, ev in CO.CHAPTERS.get(slug, [])}


def _view(m: dict, detail: bool) -> dict:
    out = {"slug": m["slug"], "title": m["title"], "menu": m["menu"], "ready": m["ready"],
           "clips": len(m["chapters"]), "total_seconds": m["total_seconds"], "urls": m["urls"] if m["ready"] else None}
    if detail:
        caps = _captions(m["slug"])
        chapters = []
        for c in m["chapters"]:
            t, cap, ev = caps.get(_ALIAS.get(c["key"], c["key"]), (None, None, None))
            chapters.append({**c, "title": t, "caption": cap, "evidence": ev})
        out.update(chapters=chapters, problems=m["problems"],
                   held_frame_total_s=round(sum(c["held_frame_s"] for c in m["chapters"]), 2),
                   disclaimer=DISCLAIMER)
    return out


def build_router(authenticate, ApiError) -> APIRouter:
    router = APIRouter(prefix="/v1")

    @router.get("/media", tags=["Media"], summary="List the narrated 3D clip sets and whether each is ready")
    def list_media(client: dict = Depends(authenticate)):
        sets = [_view(m, detail=False) for m in media3d.all_media()]
        return {"count": len(sets), "ready": sum(s["ready"] for s in sets), "sets": sets, "disclaimer": DISCLAIMER}

    @router.get("/media/{slug}", tags=["Media"], summary="One clip set: cue times, chapter captions, evidence lines, file URLs")
    def get_media(slug: str, client: dict = Depends(authenticate)):
        if slug not in media3d.SETS:
            raise ApiError(404, "not_found", f"Unknown media set '{slug}'. Use one of: {', '.join(media3d.SETS)}.")
        return _view(media3d.media(slug), detail=True)

    return router
