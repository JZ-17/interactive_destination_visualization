"""Authenticated read access to Reddit's public JSON API.

Reddit closed the anonymous .json endpoint: www.reddit.com returns 403 to
scripted requests regardless of User-Agent, and old.reddit.com redirects to a
login wall. Reading a thread now requires an OAuth token.

This uses *application-only* auth, which needs a client ID and secret but no
account password and no access to anyone's account — it can only read what is
already public. Credentials are read from the environment or a local .env file
and are never logged.
"""

from __future__ import annotations

import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "python:hidden-gems-scraper:1.0 (by /u/anonymous)"
TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
API_BASE = "https://oauth.reddit.com"
REQUEST_PAUSE = 1.05  # Reddit allows 60 requests/minute for OAuth clients

_SSL: ssl.SSLContext | None = None


def ssl_context() -> ssl.SSLContext:
    """python.org macOS builds ship without a usable CA bundle; certifi fixes it."""
    global _SSL
    if _SSL is None:
        try:
            import certifi
            _SSL = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            _SSL = ssl.create_default_context()
    return _SSL


def load_credentials(env_path: str = ".env") -> tuple[str, str] | None:
    """Read REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET from the environment or .env."""
    values = dict(os.environ)
    if os.path.exists(env_path):
        with open(env_path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                values.setdefault(key.strip(), value.strip().strip("'\""))
    cid = values.get("REDDIT_CLIENT_ID", "").strip()
    secret = values.get("REDDIT_CLIENT_SECRET", "").strip()
    if cid and secret:
        return cid, secret
    return None


def post_id(url: str) -> str:
    """Pull the base-36 submission id out of any Reddit thread URL."""
    match = re.search(r"/comments/([a-z0-9]+)", url, re.IGNORECASE)
    if not match:
        raise ValueError(f"could not find a submission id in {url!r}")
    return match.group(1)


class Reddit:
    """Minimal read-only OAuth client. No third-party dependency needed."""

    def __init__(self, client_id: str, client_secret: str):
        self._auth = (client_id, client_secret)
        self._token: str | None = None
        self._expires = 0.0

    def _fetch_token(self) -> str:
        if self._token and time.time() < self._expires - 60:
            return self._token

        import base64
        basic = base64.b64encode(":".join(self._auth).encode()).decode()
        # Script apps get app-only access via client_credentials; installed apps
        # need the installed_client grant instead. Try both before giving up.
        grants = [
            {"grant_type": "client_credentials"},
            {"grant_type": "https://oauth.reddit.com/grants/installed_client",
             "device_id": "DO_NOT_TRACK_THIS_DEVICE"},
        ]
        last_error = None
        for grant in grants:
            request = urllib.request.Request(
                TOKEN_URL,
                data=urllib.parse.urlencode(grant).encode(),
                headers={"Authorization": f"Basic {basic}", "User-Agent": USER_AGENT},
            )
            try:
                with urllib.request.urlopen(request, timeout=30, context=ssl_context()) as response:
                    payload = json.loads(response.read().decode())
                if "access_token" in payload:
                    self._token = payload["access_token"]
                    self._expires = time.time() + float(payload.get("expires_in", 3600))
                    return self._token
                last_error = payload.get("error", payload)
            except urllib.error.HTTPError as err:
                last_error = f"HTTP {err.code}"
                if err.code == 401:
                    raise SystemExit(
                        "Reddit rejected the credentials (401).\n"
                        "Check REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in .env — the ID is the\n"
                        "short string under the app name at https://www.reddit.com/prefs/apps,\n"
                        "not the app name itself."
                    ) from None
        raise SystemExit(f"could not obtain a Reddit access token: {last_error}")

    def get(self, path: str, params: dict | None = None, retries: int = 4) -> object:
        url = f"{API_BASE}{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        for attempt in range(retries):
            request = urllib.request.Request(
                url,
                headers={"Authorization": f"Bearer {self._fetch_token()}",
                         "User-Agent": USER_AGENT},
            )
            try:
                with urllib.request.urlopen(request, timeout=45, context=ssl_context()) as response:
                    remaining = response.headers.get("x-ratelimit-remaining")
                    if remaining and float(remaining) < 5:
                        time.sleep(10)  # back off before Reddit starts refusing
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as err:
                if err.code == 401:
                    self._token = None  # token expired mid-run; refresh and retry
                    continue
                if err.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                    wait = REQUEST_PAUSE * (2 ** attempt) + 2
                    print(f"  HTTP {err.code}; retrying in {wait:.0f}s", file=sys.stderr)
                    time.sleep(wait)
                    continue
                raise
            except (urllib.error.URLError, TimeoutError):
                if attempt < retries - 1:
                    time.sleep(REQUEST_PAUSE * (2 ** attempt) + 2)
                    continue
                raise
        raise RuntimeError(f"gave up fetching {url}")

    def thread(self, submission: str, sort: str = "top") -> object:
        return self.get(f"/comments/{submission}",
                        {"limit": 500, "raw_json": 1, "sort": sort, "depth": 20})

    def more_children(self, link_id: str, children: list[str]) -> list[dict]:
        """Expand 'load more comments' stubs, 100 ids per request."""
        things: list[dict] = []
        for i in range(0, len(children), 100):
            batch = children[i:i + 100]
            time.sleep(REQUEST_PAUSE)
            payload = self.get("/api/morechildren", {
                "link_id": f"t3_{link_id}",
                "children": ",".join(batch),
                "api_type": "json",
                "raw_json": 1,
                "limit_children": "false",
            })
            try:
                things.extend(payload["json"]["data"]["things"])
            except (KeyError, TypeError):
                continue
            print(f"  expanded {min(i + 100, len(children))}/{len(children)} stubs",
                  file=sys.stderr)
        return things


def connect() -> Reddit:
    creds = load_credentials()
    if not creds:
        raise SystemExit(
            "No Reddit API credentials found.\n\n"
            "Reddit's anonymous .json endpoint is closed (403 / login wall), so reading a\n"
            "thread now needs an app-only OAuth token. To create one:\n\n"
            "  1. Go to https://www.reddit.com/prefs/apps\n"
            "  2. 'create another app...' -> type: script -> redirect uri: http://localhost:8080\n"
            "  3. Copy the id under the app name, and the secret\n"
            "  4. Put them in a .env file next to this script:\n\n"
            "       REDDIT_CLIENT_ID=your_id_here\n"
            "       REDDIT_CLIENT_SECRET=your_secret_here\n\n"
            "This grants read-only access to public posts. It does not need your password."
        )
    return Reddit(*creds)
