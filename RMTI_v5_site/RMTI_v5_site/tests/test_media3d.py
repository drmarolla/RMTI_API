"""Guard rails for the narrated 3D clip sets. Run: python -m unittest discover -s tests

- loader logic is tested against a throwaway folder (no real media needed)
- the real-files test FAILS if a set has started to be uploaded but is incomplete or inconsistent;
  it is skipped while no media exists at all, so CI stays green before the first upload.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import media3d  # noqa: E402


def _make_set(folder: Path, slug: str, n: int, lengths=None, drop=None):
    lengths = lengths or [8.0] * n
    starts, t = [], 0.0
    for L in lengths:
        starts.append(round(t, 2)); t += L
    for k, name in media3d.FILES.items():
        if k == drop:
            continue
        p = folder / name.format(slug=slug)
        if k == "cues":
            p.write_text(json.dumps({"clip_start_seconds": starts, "clip_length_seconds": lengths, "total_seconds": round(t, 2)}))
        else:
            p.write_bytes(b"x" * 4096)


class LoaderLogic(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["RMTI_MEDIA_DIR"] = self.tmp.name
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        os.environ.pop("RMTI_MEDIA_DIR", None)
        self.tmp.cleanup()

    def test_complete_set_is_ready_and_reports_held_frames(self):
        _make_set(self.dir, "liver", 5, [8, 8, 8, 11.4, 11.3])
        m = media3d.media("liver")
        self.assertTrue(m["ready"], m["problems"])
        self.assertEqual([c["key"] for c in m["chapters"]], media3d.SITE_KEYS)
        self.assertEqual(m["chapters"][3]["held_frame_s"], 3.4)

    def test_missing_file_is_reported_not_ready(self):
        _make_set(self.dir, "lung", 5, drop="audio")
        m = media3d.media("lung")
        self.assertFalse(m["ready"])
        self.assertIn("missing lung_narration.mp3", m["problems"])

    def test_wrong_clip_count_is_reported(self):
        _make_set(self.dir, "breast", 4)
        self.assertFalse(media3d.media("breast")["ready"])

    def test_lfs_pointer_stub_is_ignored(self):
        _make_set(self.dir, "liver", 5)
        (self.dir / "liver_3d2d.mp4").write_bytes(b"version https://git-lfs")   # pointer stub, tiny
        self.assertFalse(media3d.media("liver")["ready"])

    def test_core_set_has_six_chapters(self):
        _make_set(self.dir, "rmti_explained", 6)
        self.assertTrue(media3d.media("rmti_explained")["ready"])

    def test_unknown_slug(self):
        with self.assertRaises(KeyError):
            media3d.media("kidney")


class ApiRoutes(unittest.TestCase):
    def setUp(self):
        try:
            from fastapi import FastAPI
            from fastapi.responses import JSONResponse
            from fastapi.testclient import TestClient
        except Exception:                                   # pragma: no cover
            self.skipTest("fastapi/httpx not installed")
        import api_media

        class ApiError(Exception):
            def __init__(self, status, code, detail):
                self.status, self.code, self.detail = status, code, detail

        app = FastAPI()

        @app.exception_handler(ApiError)
        def _h(request, exc):
            return JSONResponse({"status": exc.status, "code": exc.code, "detail": exc.detail}, status_code=exc.status)

        app.include_router(api_media.build_router(lambda: {"tier": "test"}, ApiError))
        self.client = TestClient(app)
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["RMTI_MEDIA_DIR"] = self.tmp.name
        _make_set(Path(self.tmp.name), "liver", 5, [8, 8, 8, 11.4, 11.3])

    def tearDown(self):
        os.environ.pop("RMTI_MEDIA_DIR", None)
        self.tmp.cleanup()

    def test_list(self):
        r = self.client.get("/v1/media").json()
        self.assertEqual(r["count"], 4)
        self.assertEqual(r["ready"], 1)

    def test_detail_has_cues_and_disclaimer(self):
        r = self.client.get("/v1/media/liver").json()
        self.assertTrue(r["ready"])
        self.assertEqual(r["clips"], 5)
        self.assertEqual(r["held_frame_total_s"], 6.7)
        self.assertIn("not a medical device", r["disclaimer"])

    def test_unknown_slug_is_404(self):
        self.assertEqual(self.client.get("/v1/media/kidney").status_code, 404)

    def test_not_ready_set_hides_urls(self):
        r = self.client.get("/v1/media/lung").json()
        self.assertFalse(r["ready"])
        self.assertIsNone(r["urls"])


class RealFiles(unittest.TestCase):
    def test_every_started_set_is_complete(self):
        os.environ.pop("RMTI_MEDIA_DIR", None)
        started = [s for s in media3d.SETS if any(media3d._find(n.format(slug=s)) for n in media3d.FILES.values())]
        if not started:
            self.skipTest("no 3D media uploaded yet")
        for slug in started:
            m = media3d.media(slug)
            self.assertTrue(m["ready"], f"{slug}: {m['problems']}")


if __name__ == "__main__":
    unittest.main()
