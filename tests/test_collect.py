import unittest
from unittest.mock import patch
from collect.github_client import GitHubClient
from collect.main import issue_records


class CollectorTests(unittest.TestCase):
    def test_pull_requests_are_excluded(self):
        self.assertEqual(issue_records([{"id": 1}, {"id": 2, "pull_request": {}}]), [{"id": 1}])

    def test_pagination_follows_link(self):
        client = GitHubClient()
        with patch.object(client, "get", side_effect=[
            ([{"id": 1}], '<https://api.github.com/repos/a/b/issues?page=2>; rel="next"'),
            ([{"id": 2}], '')]) as get:
            self.assertEqual(list(client.pages("/repos/a/b/issues")),
                             [([{"id": 1}], False), ([{"id": 2}], False)])
            self.assertEqual(get.call_count, 2)

    def test_page_cap_marks_incomplete_data(self):
        client = GitHubClient()
        with patch.object(client, "get", return_value=(
            [{"id": 1}], '<https://api.github.com/repos/a/b/issues?page=2>; rel="next"')) as get:
            self.assertEqual(list(client.pages("/repos/a/b/issues", max_pages=1)),
                             [([{"id": 1}], True)])
            self.assertEqual(get.call_count, 1)

    def test_untrusted_pagination_host_is_rejected(self):
        with self.assertRaises(ValueError):
            GitHubClient("fake-token").get("https://example.com/issues")


if __name__ == "__main__":
    unittest.main()
