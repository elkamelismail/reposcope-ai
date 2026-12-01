"""Small, serial, read-only GitHub REST client."""
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen


class GitHubClient:
    def __init__(self, token=None, retries=3):
        self.headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "RepoScope-AI-capstone",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if token:
            self.headers["Authorization"] = f"Bearer {token}"
        self.retries = retries

    def get(self, url):
        if urlparse(url).scheme != "https" or urlparse(url).netloc != "api.github.com":
            raise ValueError("Only HTTPS api.github.com URLs are allowed")
        for attempt in range(self.retries + 1):
            try:
                with urlopen(Request(url, headers=self.headers), timeout=30) as response:
                    return json.load(response), response.headers.get("Link", "")
            except HTTPError as exc:
                if exc.code in (403, 429):
                    # Stop rather than retry early or block for a long reset period.
                    reset = exc.headers.get("X-RateLimit-Reset", "unknown")
                    retry = exc.headers.get("Retry-After", "unspecified")
                    raise RuntimeError(
                        f"GitHub denied/rate-limited the request (HTTP {exc.code}). "
                        f"Retry-After seconds: {retry}; reset UTC epoch: {reset}. "
                        "Check permissions or wait before rerunning."
                    ) from None
                if exc.code < 500 or attempt == self.retries:
                    raise RuntimeError(f"GitHub request failed: HTTP {exc.code}") from None
            except (URLError, TimeoutError):
                if attempt == self.retries:
                    raise RuntimeError("GitHub network request failed after retries") from None
            time.sleep(2 ** attempt)

    def pages(self, path, params=None, max_pages=None):
        url = "https://api.github.com" + path + "?" + urlencode(params or {})
        page_count = 0
        while url:
            records, links = self.get(url)
            if not isinstance(records, list):
                raise ValueError("Expected a list response")
            page_count += 1
            next_url = next((part.split(";", 1)[0].strip().strip("<>")
                             for part in links.split(",") if 'rel="next"' in part), None)
            truncated = bool(next_url and max_pages and page_count >= max_pages)
            yield records, truncated
            if truncated:
                return
            url = next_url
