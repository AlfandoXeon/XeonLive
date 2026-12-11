from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from xeonlive import create_app
from xeonlive.config import AppConfig


class XeonLiveTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base_dir = Path(self._tmp.name)
        self.share_dir = self.base_dir / "share"
        self.upload_dir = self.base_dir / "upload"
        self.share_dir.mkdir()
        self.upload_dir.mkdir()

        # Seed sample files in share workspace
        (self.share_dir / "promo.txt").write_text("Konten endorse XeonLive", encoding="utf-8")
        (self.share_dir / "clip.mp4").write_bytes(b"0123456789ABCDEF")
        sub = self.share_dir / "Mei"
        sub.mkdir()
        (sub / "catatan.txt").write_text("Catatan subfolder", encoding="utf-8")

        # Seed private file in upload workspace
        (self.upload_dir / "rahasia.txt").write_text("Data privat", encoding="utf-8")

        self.config_file = self.base_dir / "config.json"
        self.config_file.write_text(
            json.dumps(
                {
                    "app_name": "XeonLive",
                    "host": "127.0.0.1",
                    "port": 8080,
                    "share_path": str(self.share_dir),
                    "upload_path": str(self.upload_dir),
                    "auto_create_dirs": True,
                    "show_hidden_files": False,
                    "max_upload_mb": 50,
                }
            ),
            encoding="utf-8",
        )

        self.app = create_app(self.config_file)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_default_project_config_matches_requirements(self) -> None:
        project_config = AppConfig.from_file(Path(__file__).resolve().parent.parent / "config.json")
        self.assertEqual(project_config.app_name, "XeonLive")
        self.assertEqual(project_config.share_path, Path(r"E:\kontenn\video endorse").resolve())
        self.assertEqual(project_config.upload_path, Path(r"E:\kontenn\mentahan bahann").resolve())

    def test_index_page_hides_upload_browser_and_shows_share(self) -> None:
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("XeonLive", html)
        self.assertIn("File Share", html)
        self.assertIn("Unggah File", html)
        self.assertNotIn("Folder Upload", html)
        self.assertNotIn("mentahan bahann", html)

    def test_upload_workspace_is_private_and_cannot_be_browsed_or_read(self) -> None:
        list_resp = self.client.get("/api/files?workspace=upload")
        self.assertEqual(list_resp.status_code, 403)

        preview_resp = self.client.get("/api/preview/upload/rahasia.txt")
        self.assertEqual(preview_resp.status_code, 403)

        dl_resp = self.client.get("/api/download/upload/rahasia.txt")
        self.assertEqual(dl_resp.status_code, 403)

    def test_list_share_directory_and_subfolder(self) -> None:
        response = self.client.get("/api/files?workspace=share")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        names = [item["name"] for item in data["entries"]]
        self.assertEqual(names[0], "Mei")
        self.assertIn("promo.txt", names)
        self.assertIn("clip.mp4", names)

        sub_response = self.client.get("/api/files?workspace=share&path=Mei")
        self.assertEqual(sub_response.status_code, 200)
        sub_data = sub_response.get_json()
        self.assertEqual([item["name"] for item in sub_data["entries"]], ["catatan.txt"])

    def test_path_traversal_is_blocked(self) -> None:
        resp_list = self.client.get("/api/files?workspace=share&path=../../Windows")
        self.assertEqual(resp_list.status_code, 403)

        resp_dl = self.client.get("/api/download/share/..%2F..%2Fsecret.txt")
        self.assertIn(resp_dl.status_code, (403, 404))

    def test_upload_conflict_returns_409_and_supports_auto_or_manual_rename(self) -> None:
        first = self.client.post(
            "/api/upload",
            data={
                "workspace": "upload",
                "files": (io.BytesIO(b"hello first"), "video_hp.mp4"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(first.status_code, 201)
        self.assertTrue((self.upload_dir / "video_hp.mp4").exists())

        # Default behavior: reject duplicate with 409 Conflict
        duplicate = self.client.post(
            "/api/upload",
            data={
                "workspace": "upload",
                "files": (io.BytesIO(b"hello duplicate"), "video_hp.mp4"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(duplicate.status_code, 409)
        dup_data = duplicate.get_json()
        self.assertEqual(dup_data["code"], "FILE_EXISTS")
        self.assertEqual(dup_data["conflicts"][0]["filename"], "video_hp.mp4")
        self.assertEqual(dup_data["conflicts"][0]["suggested_name"], "video_hp (1).mp4")
        # Original file must remain intact
        self.assertEqual((self.upload_dir / "video_hp.mp4").read_bytes(), b"hello first")

        # Auto-rename option
        auto_rename = self.client.post(
            "/api/upload",
            data={
                "workspace": "upload",
                "conflict_action": "rename",
                "files": (io.BytesIO(b"hello auto"), "video_hp.mp4"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(auto_rename.status_code, 201)
        self.assertTrue((self.upload_dir / "video_hp (1).mp4").exists())
        self.assertEqual((self.upload_dir / "video_hp (1).mp4").read_bytes(), b"hello auto")

        # Manual rename via custom_names
        manual_rename = self.client.post(
            "/api/upload",
            data={
                "workspace": "upload",
                "custom_names": "video_hp_revisi.mp4",
                "files": (io.BytesIO(b"hello manual"), "video_hp.mp4"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(manual_rename.status_code, 201)
        self.assertTrue((self.upload_dir / "video_hp_revisi.mp4").exists())
        self.assertEqual((self.upload_dir / "video_hp_revisi.mp4").read_bytes(), b"hello manual")

    def test_upload_to_share_workspace_is_forbidden(self) -> None:
        resp = self.client.post(
            "/api/upload",
            data={
                "workspace": "share",
                "files": (io.BytesIO(b"blocked"), "nope.txt"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(resp.status_code, 403)

    def test_preview_supports_http_range_and_download_sets_attachment(self) -> None:
        range_resp = self.client.get(
            "/api/preview/share/clip.mp4",
            headers={"Range": "bytes=0-3"},
        )
        try:
            self.assertEqual(range_resp.status_code, 206)
            self.assertEqual(range_resp.data, b"0123")
        finally:
            range_resp.close()

        dl_resp = self.client.get("/api/download/share/promo.txt")
        try:
            self.assertEqual(dl_resp.status_code, 200)
            self.assertIn("attachment", dl_resp.headers.get("Content-Disposition", ""))
            self.assertEqual(dl_resp.data, b"Konten endorse XeonLive")
        finally:
            dl_resp.close()

    def test_activity_log_records_access_download_upload_and_blocked(self) -> None:
        log_path = self.base_dir / "log.json"

        # 1. Access homepage
        self.client.get("/", environ_base={"REMOTE_ADDR": "192.168.100.45"})
        # 2. Download file
        dl = self.client.get(
            "/api/download/share/promo.txt",
            environ_base={"REMOTE_ADDR": "192.168.100.45"},
        )
        dl.close()
        # 3. Upload file
        self.client.post(
            "/api/upload",
            data={"workspace": "upload", "files": (io.BytesIO(b"abc"), "rekaman.mp4")},
            content_type="multipart/form-data",
            environ_base={"REMOTE_ADDR": "192.168.100.50"},
        )
        # 4. Upload conflict
        self.client.post(
            "/api/upload",
            data={"workspace": "upload", "files": (io.BytesIO(b"xyz"), "rekaman.mp4")},
            content_type="multipart/form-data",
            environ_base={"REMOTE_ADDR": "192.168.100.50"},
        )
        # 5. Blocked private upload folder read
        self.client.get(
            "/api/files?workspace=upload",
            environ_base={"REMOTE_ADDR": "192.168.100.99"},
        )

        self.assertTrue(log_path.exists())
        entries = json.loads(log_path.read_text(encoding="utf-8"))
        events = [(e["event"], e["client_ip"], e["filename"]) for e in entries]

        self.assertIn(("access", "192.168.100.45", ""), events)
        self.assertIn(("download", "192.168.100.45", "promo.txt"), events)
        self.assertIn(("upload", "192.168.100.50", "rekaman.mp4"), events)
        self.assertIn(("upload_conflict", "192.168.100.50", "rekaman.mp4"), events)
        self.assertIn(("blocked", "192.168.100.99", ""), events)


if __name__ == "__main__":
    unittest.main()
