import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from collect.cloud_load import prepare_run, upload_once


class CloudLoadTests(unittest.TestCase):
    def test_partial_run_rejected_before_cloud_calls(self):
        with patch("collect.cloud_load.validate_run", return_value={"status": "passed", "collection_status": "partial"}):
            with self.assertRaises(ValueError):
                prepare_run(Path("demo"))

    def test_existing_object_with_different_content_is_rejected(self):
        blob = Mock()
        blob.exists.return_value = True
        blob.metadata = {"sha256": "different"}
        bucket = Mock()
        bucket.blob.return_value = blob
        with self.assertRaises(ValueError):
            upload_once(bucket, "runs/demo/file.json", b"{}", "application/json")
        blob.upload_from_string.assert_not_called()

    def test_upload_uses_create_only_precondition_and_skips_replay(self):
        blob = Mock()
        blob.exists.return_value = False
        bucket = Mock()
        bucket.blob.return_value = blob
        self.assertTrue(upload_once(bucket, "file.json", b"{}", "application/json"))
        self.assertEqual(blob.upload_from_string.call_args.kwargs["if_generation_match"], 0)
        blob.exists.return_value = True
        blob.upload_from_string.reset_mock()
        self.assertFalse(upload_once(bucket, "file.json", b"{}", "application/json"))
        blob.upload_from_string.assert_not_called()

    def test_observations_preserve_original_collection_time(self):
        with TemporaryDirectory() as temp:
            run = Path(temp) / "run_123"
            folder = run / "owner__repo"
            folder.mkdir(parents=True)
            manifest = {"started_at": "2026-11-01T10:00:00Z", "repositories": [{"repository": "owner/repo"}]}
            (run / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            for name, value in (("repository.json", {"id": 1}), ("issues_raw_0001.json", []),
                                ("issues_filtered_0001.json", []), ("milestones_raw_0001.json", [])):
                (folder / name).write_text(json.dumps(value), encoding="utf-8")
            with patch("collect.cloud_load.validate_run", return_value={"status": "passed", "collection_status": "success"}):
                rows, files = prepare_run(run)
            self.assertEqual(rows["repositories"][0]["collected_at"], "2026-11-01T10:00:00+00:00")
            self.assertEqual(rows["repositories"][0]["payload"], {"id": 1})
            self.assertEqual(rows["issues"], [])
            self.assertEqual(len(files), 5)


if __name__ == "__main__":
    unittest.main()
