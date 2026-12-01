import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from collect.validate import validate_run


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name)
        self.folder = self.run / "owner__repo"
        self.folder.mkdir()
        self.issue = {"id": 1, "number": 1, "title": "Example", "comments": 0,
                      "state": "open", "user": {"id": 2, "login": "author"}, "milestone": None,
                      "repository_url": "https://api.github.com/repos/owner/repo",
                      "created_at": "2026-11-01T00:00:00Z", "updated_at": "2026-11-02T00:00:00Z",
                      "closed_at": None}
        self.summary = {"repository": "owner/repo", "issues": 1, "milestones": 0,
                        "pull_requests_excluded": 0, "issues_truncated": False,
                        "milestones_truncated": False}

    def write_fixture(self, issues=None):
        issues = [self.issue] if issues is None else issues
        for name, value in (("repository.json", {"id": 9, "full_name": "owner/repo"}),
                            ("issues_raw_0001.json", issues), ("issues_filtered_0001.json", issues),
                            ("milestones_raw_0001.json", [])):
            (self.folder / name).write_text(json.dumps(value), encoding="utf-8")
        (self.run / "manifest.json").write_text(json.dumps({"status": "success",
            "issue_updated_since": "2026-11-01T00:00:00Z", "repositories": [self.summary]}), encoding="utf-8")

    def test_valid_data_and_optional_missing_author(self):
        self.issue["user"] = None
        self.write_fixture()
        result = validate_run(self.run)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["warning_count"], 1)

    def test_duplicate_ids_fail(self):
        self.summary["issues"] = 2
        self.write_fixture([self.issue, self.issue])
        self.assertEqual(validate_run(self.run)["status"], "failed")

    def test_bad_dates_and_missing_milestone_fail(self):
        self.issue.update(closed_at="2026-10-01T00:00:00Z", state="closed", milestone={"id": 99})
        self.write_fixture()
        errors = validate_run(self.run)["repositories"][0]["errors"]
        self.assertTrue(any("closure date" in error for error in errors))
        self.assertTrue(any("milestone" in error for error in errors))

    def test_raw_filtered_mismatch_fails(self):
        self.write_fixture()
        (self.folder / "issues_filtered_0001.json").write_text("[]", encoding="utf-8")
        result = validate_run(self.run)
        self.assertEqual(result["status"], "failed")
        self.assertTrue(any("raw records" in error for error in result["repositories"][0]["errors"]))


if __name__ == "__main__":
    unittest.main()
