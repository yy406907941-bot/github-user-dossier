#!/usr/bin/env python3
"""gh_user_dossier.py 的离线测试：本地模拟 GitHub REST API，不访问真实网络。"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib import parse

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "src" / "gh_user_dossier.py"
sys.path.insert(0, str(ROOT / "src"))

import gh_user_dossier  # noqa: E402


def make_repo(
    owner: str,
    name: str,
    *,
    fork: bool = False,
    language: str = "Python",
    description: Optional[str] = "A test repository.",
    topics: Optional[List[str]] = None,
    stars: int = 1,
    forks: int = 0,
    created: str = "2024-01-01T00:00:00Z",
    pushed: str = "2025-01-01T00:00:00Z",
    updated: Optional[str] = None,
    archived: bool = False,
) -> Dict[str, Any]:
    full_name = f"{owner}/{name}"
    return {
        "id": abs(hash(full_name)) % 1000000,
        "name": name,
        "full_name": full_name,
        "html_url": f"https://github.com/{full_name}",
        "description": description,
        "homepage": "",
        "language": language,
        "topics": topics or [],
        "stargazers_count": stars,
        "forks_count": forks,
        "open_issues_count": 0,
        "size": 100,
        "archived": archived,
        "disabled": False,
        "fork": fork,
        "is_template": False,
        "visibility": "public",
        "default_branch": "main",
        "node_id": f"R_kgDO_{name}",
        "forks_url": f"https://api.github.com/repos/{full_name}/forks",
        "license": {"key": "mit", "name": "MIT License", "spdx_id": "MIT"},
        "created_at": created,
        "updated_at": updated or pushed,
        "pushed_at": pushed,
    }


class MockState:
    def __init__(self) -> None:
        self.require_token = True
        self.expected_token = "test-token"
        self.max_page_size = 2
        self.rate_limit_on: Optional[Tuple[str, str]] = None
        self.missing_profiles = set()
        self.missing_repos = set()
        self.missing_events = set()
        self.requests: List[Dict[str, Any]] = []

        self.profiles: Dict[str, Dict[str, Any]] = {
            "alice": {
                "login": "alice",
                "id": 1001,
                "name": "Alice Example",
                "bio": "Security researcher & tool builder | open-source enthusiast",
                "company": "Acme Lab",
                "location": "Hong Kong",
                "blog": "https://alice.example",
                "email": "alice@example.com",
                "twitter_username": "alice",
                "hireable": True,
                "public_repos": 6,
                "public_gists": 2,
                "followers": 12,
                "following": 3,
                "created_at": "2020-01-02T03:04:05Z",
                "updated_at": "2026-12-01T00:00:00Z",
                "avatar_url": "https://avatars.githubusercontent.com/u/1001",
                "html_url": "https://github.com/alice",
                "type": "User",
            },
            "bob": {
                "login": "bob",
                "id": 1002,
                "name": "Bob Builder",
                "bio": "Builds reliable systems.",
                "company": "BobCo",
                "location": "Berlin",
                "public_repos": 5,
                "followers": 50,
                "following": 2,
                "created_at": "2018-05-06T00:00:00Z",
                "updated_at": "2026-11-01T00:00:00Z",
                "html_url": "https://github.com/bob",
                "type": "User",
            },
            "carol": {
                "login": "carol",
                "id": 1003,
                "name": "Carol Coder",
                "bio": "Frontend & design systems.",
                "location": "Lisbon",
                "public_repos": 4,
                "followers": 20,
                "following": 1,
                "created_at": "2019-06-07T00:00:00Z",
                "updated_at": "2026-10-01T00:00:00Z",
                "html_url": "https://github.com/carol",
                "type": "User",
            },
            "dave": {
                "login": "dave",
                "id": 1004,
                "name": "Dave Debugger",
                "bio": "Debugging all the things.",
                "public_repos": 1,
                "followers": 3,
                "following": 0,
                "created_at": "2021-01-01T00:00:00Z",
                "updated_at": "2026-09-01T00:00:00Z",
                "html_url": "https://github.com/dave",
                "type": "User",
            },
        }
        # Raw-only fields: trimmed dossier objects must not contain these.
        for login, profile in self.profiles.items():
            profile["node_id"] = f"MDQ6VXNlcj{profile['id']}"
            profile["site_admin"] = False
            profile["url"] = f"https://api.github.com/users/{login}"

        long_description = (
            "Beta service.\nSecond line with | pipe and *stars* and <script>alert(1)</script> "
            "and a very long tail used to test clipping in markdown output."
        )
        self.repos: Dict[str, List[Dict[str, Any]]] = {
            "alice": [
                make_repo(
                    "alice",
                    "forked-lib",
                    fork=True,
                    description="A fork of an upstream library.",
                    pushed="2026-12-25T00:00:00Z",
                    created="2026-12-24T00:00:00Z",
                ),
                make_repo(
                    "alice",
                    "alpha",
                    description="Alpha toolkit for security automation.",
                    topics=["security", "automation"],
                    language="Python",
                    stars=42,
                    forks=5,
                    created="2024-01-01T00:00:00Z",
                    pushed="2026-12-20T00:00:00Z",
                ),
                make_repo(
                    "alice",
                    "beta",
                    description=long_description,
                    topics=["cli", "backend"],
                    language="Go",
                    stars=10,
                    forks=1,
                    created="2024-02-01T00:00:00Z",
                    pushed="2026-12-18T00:00:00Z",
                ),
                make_repo(
                    "alice",
                    "gamma",
                    description=None,
                    topics=[],
                    language="Python",
                    stars=1,
                    forks=0,
                    created="2024-03-01T00:00:00Z",
                    pushed="2026-11-01T00:00:00Z",
                ),
                make_repo(
                    "alice",
                    "delta",
                    description="Delta web UI",
                    topics=["web"],
                    language="JavaScript",
                    stars=3,
                    forks=0,
                    created="2024-04-01T00:00:00Z",
                    pushed="2026-10-10T00:00:00Z",
                ),
                make_repo(
                    "alice",
                    "epsilon",
                    description="Epsilon parser",
                    topics=["parser"],
                    language="Rust",
                    stars=7,
                    forks=0,
                    created="2024-05-01T00:00:00Z",
                    pushed="2026-09-09T00:00:00Z",
                ),
            ],
            "bob": [
                make_repo("bob", "fork-recent", fork=True, description="Fork.", pushed="2026-12-29T00:00:00Z", created="2026-12-28T00:00:00Z"),
                make_repo("bob", "zeta", description="Zeta engine", language="Rust", pushed="2026-12-20T00:00:00Z", created="2026-12-01T00:00:00Z"),
                make_repo("bob", "eta", description="Eta toolkit", language="Go", pushed="2026-12-10T00:00:00Z", created="2026-11-01T00:00:00Z"),
                make_repo("bob", "theta", description="Theta CLI", language="Python", pushed="2026-11-01T00:00:00Z", created="2026-10-01T00:00:00Z"),
                make_repo("bob", "iota", description="Iota library", language="Python", pushed="2026-10-01T00:00:00Z", created="2026-09-01T00:00:00Z"),
            ],
            "carol": [
                make_repo("carol", "fork-design", fork=True, description="Forked design system.", language="TypeScript", pushed="2026-12-25T00:00:00Z", created="2026-12-24T00:00:00Z"),
                make_repo("carol", "one", description="One design system", language="TypeScript", pushed="2026-12-01T00:00:00Z", created="2026-11-01T00:00:00Z"),
                make_repo("carol", "two", description="Two components", language="CSS", pushed="2026-11-01T00:00:00Z", created="2026-10-01T00:00:00Z"),
                make_repo("carol", "three", description="Three docs", language="JavaScript", pushed="2026-10-01T00:00:00Z", created="2026-09-01T00:00:00Z"),
            ],
            "dave": [
                make_repo("dave", "solo", description="Solo debugging tool", language="Python", pushed="2026-08-01T00:00:00Z", created="2026-07-01T00:00:00Z"),
            ],
        }

        self.starred: List[Dict[str, Any]] = [
            {
                "starred_at": "2026-12-15T00:00:00Z",
                "repo": make_repo("org", "tool-a", description="Tool A for security workflows.", topics=["security"], language="Python", stars=1200, forks=80, pushed="2026-12-10T00:00:00Z"),
            },
            {
                "starred_at": "2026-11-20T00:00:00Z",
                "repo": make_repo("org", "tool-b", description="Tool B for infrastructure.", topics=["infra"], language="Go", stars=800, forks=30, pushed="2026-11-15T00:00:00Z"),
            },
            {
                "starred_at": "2026-10-10T00:00:00Z",
                "repo": make_repo("org", "tool-c", description=None, topics=[], language="Rust", stars=300, forks=5, pushed="2026-09-01T00:00:00Z"),
            },
            {
                "starred_at": "2026-09-05T00:00:00Z",
                "repo": make_repo("org", "tool-d", description="Tool D for data pipelines.", topics=["data"], language="Python", stars=50, forks=2, pushed="2026-08-01T00:00:00Z"),
            },
        ]

        self.following = ["bob", "carol", "dave"]
        self.events: Dict[str, List[Dict[str, Any]]] = {
            "alice": [
                {
                    "id": "evt-1",
                    "type": "PushEvent",
                    "created_at": "2026-12-20T10:00:00Z",
                    "repo": {"name": "alice/alpha"},
                    "payload": {
                        "ref": "refs/heads/main",
                        "size": 2,
                        "commits": [{"message": "one"}, {"message": "two"}],
                    },
                },
                {
                    "id": "evt-2",
                    "type": "WatchEvent",
                    "created_at": "2026-12-19T09:00:00Z",
                    "repo": {"name": "org/tool-a"},
                    "payload": {"action": "started"},
                },
                {
                    "id": "evt-3",
                    "type": "PullRequestEvent",
                    "created_at": "2026-12-18T08:00:00Z",
                    "repo": {"name": "alice/beta"},
                    "payload": {
                        "action": "closed",
                        "number": 7,
                        "pull_request": {
                            "number": 7,
                            "title": "Fix parser edge case",
                            "merged": True,
                        },
                    },
                },
                {
                    "id": "evt-4",
                    "type": "IssuesEvent",
                    "created_at": "2026-12-17T07:00:00Z",
                    "repo": {"name": "org/tool-b"},
                    "payload": {
                        "action": "opened",
                        "issue": {"number": 12, "title": "Document config"},
                    },
                },
                {
                    "id": "evt-5",
                    "type": "CreateEvent",
                    "created_at": "2026-12-16T06:00:00Z",
                    "repo": {"name": "alice/gamma"},
                    "payload": {"ref": "v1.0", "ref_type": "tag"},
                },
            ]
        }


class MockHandler(BaseHTTPRequestHandler):
    server_version = "MockGitHub/1.0"

    @property
    def state(self) -> MockState:
        return self.server.mock_state  # type: ignore[attr-defined]

    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
        return

    def _send_json(
        self,
        status: int,
        payload: Any,
        *,
        rate_limited: bool = False,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-RateLimit-Limit", "5000")
        self.send_header("X-RateLimit-Remaining", "0" if rate_limited else "4999")
        self.send_header("X-RateLimit-Reset", str(int(time.time()) + 3600))
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(data)

    def _rate_limited(self, kind: str, login: str) -> bool:
        return self.state.rate_limit_on == (kind, login)

    def _paged(
        self,
        items: List[Any],
        path: str,
        query: Dict[str, List[str]],
        *,
        link_base: str,
    ) -> None:
        page = max(1, int(query.get("page", ["1"])[0]))
        requested = max(1, int(query.get("per_page", ["30"])[0]))
        size = min(requested, self.state.max_page_size)
        start = (page - 1) * size
        page_items = items[start : start + size]
        links = []
        if start + size < len(items):
            links.append(
                f'<{link_base}{path}?page={page + 1}&per_page={size}>; rel="next"'
            )
            links.append(
                f'<{link_base}{path}?page={math.ceil(len(items) / size)}&per_page={size}>; rel="last"'
            )
        self._send_json(200, page_items, extra_headers={"Link": ", ".join(links)} if links else None)

    def do_GET(self) -> None:  # noqa: N802
        parsed = parse.urlparse(self.path)
        path = parsed.path
        query = parse.parse_qs(parsed.query, keep_blank_values=True)
        state = self.state
        state.requests.append({"path": path, "query": {k: v[0] for k, v in query.items()}})

        if state.require_token:
            auth = self.headers.get("Authorization", "")
            if auth != f"Bearer {state.expected_token}":
                self._send_json(401, {"message": "Bad credentials"})
                return

        segments = [segment for segment in path.split("/") if segment]
        if len(segments) < 2 or segments[0] != "users":
            self._send_json(404, {"message": "Not Found"})
            return
        login = segments[1]
        endpoint = "/".join(segments[2:]) if len(segments) > 2 else "profile"

        if endpoint == "profile":
            if self._rate_limited("profile", login):
                self._send_json(
                    403,
                    {"message": "API rate limit exceeded for user ID 1."},
                    rate_limited=True,
                )
                return
            if login in state.missing_profiles or login not in state.profiles:
                self._send_json(404, {"message": "Not Found"})
                return
            self._send_json(200, state.profiles[login])
            return

        if endpoint == "repos":
            if self._rate_limited("repos", login):
                self._send_json(
                    403,
                    {"message": "API rate limit exceeded for user ID 1."},
                    rate_limited=True,
                )
                return
            if login in state.missing_repos or login not in state.repos:
                self._send_json(404, {"message": "Not Found"})
                return
            repos = [dict(repo) for repo in state.repos[login]]
            sort = query.get("sort", ["pushed"])[0]
            field = {"pushed": "pushed_at", "created": "created_at", "updated": "updated_at"}.get(sort, "pushed_at")
            repos.sort(key=lambda r: (r.get(field) or "", r.get("full_name") or ""), reverse=True)
            self._paged(repos, path, query, link_base=state.base_url)
            return

        if endpoint == "starred":
            if login != "alice":
                self._send_json(200, [])
                return
            items = sorted(
                [dict(item) for item in state.starred],
                key=lambda item: item.get("starred_at") or "",
                reverse=True,
            )
            self._paged(items, path, query, link_base=state.base_url)
            return

        if endpoint == "following":
            if login != "alice":
                self._send_json(200, [])
                return
            users = [
                dict(
                    state.profiles.get(
                        name,
                        {
                            "login": name,
                            "html_url": f"https://github.com/{name}",
                        },
                    )
                )
                for name in state.following
            ]
            self._paged(users, path, query, link_base=state.base_url)
            return

        if endpoint == "events/public":
            if login != "alice":
                self._send_json(200, [])
                return
            if self._rate_limited("events", login):
                self._send_json(
                    403,
                    {"message": "API rate limit exceeded for user ID 1."},
                    rate_limited=True,
                )
                return
            if login in state.missing_events:
                self._send_json(404, {"message": "Not Found"})
                return
            self._paged(
                [dict(event) for event in state.events.get("alice", [])],
                path,
                query,
                link_base=state.base_url,
            )
            return

        self._send_json(404, {"message": "Not Found"})


class MockServer:
    def __init__(self) -> None:
        self.state = MockState()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
        self.server.daemon_threads = True
        self.server.mock_state = self.state  # type: ignore[attr-defined]
        host, port = self.server.server_address[:2]
        self.state.base_url = f"http://{host}:{port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


class DossierCliTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="gh-dossier-test-")
        self.out_dir = Path(self.temp.name) / "out"
        self.mock = MockServer()
        self.addCleanup(self.mock.close)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def run_cli(
        self,
        *extra: str,
        target: str = "alice",
        token: Optional[str] = "test-token",
        output: Optional[Path] = None,
        timeout: float = 30.0,
        cli_path: Optional[Path] = None,
    ) -> Tuple[subprocess.CompletedProcess, Path]:
        out_path = output or (self.out_dir / f"{target}.md")
        args = [
            sys.executable,
            str(cli_path or CLI),
            target,
            "-o",
            str(out_path),
            "--api-base",
            self.mock.state.base_url,
            "--no-gh-cli",
            "--request-delay",
            "0",
            "--timeout",
            "5",
        ] + list(extra)
        env = os.environ.copy()
        env.pop("GITHUB_TOKEN", None)
        env.pop("GH_TOKEN", None)
        if token is not None:
            env["GITHUB_TOKEN"] = token
        result = subprocess.run(
            args,
            cwd=str(self.temp.name),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            timeout=timeout,
            env=env,
        )
        return result, out_path

    def read_json(self, md_path: Path) -> Dict[str, Any]:
        return json.loads(md_path.with_suffix(".json").read_text(encoding="utf-8"))

    def count_requests(self, path: str) -> int:
        return sum(1 for request in self.mock.state.requests if request["path"] == path)


class FullCollectionTests(DossierCliTestCase):
    def test_full_collection_markdown_json_and_pagination(self) -> None:
        result, md_path = self.run_cli()
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        self.assertTrue(md_path.exists())
        json_path = md_path.with_suffix(".json")
        self.assertTrue(json_path.exists())

        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)

        # English is the default/standard language.
        self.assertIn("# GitHub User Dossier: Alice Example (@alice)", markdown)
        self.assertIn("## 0. Overview (Quick Context for AI)", markdown)
        self.assertIn("## 1. Profile", markdown)
        self.assertIn("## 2. Own Public Projects (5)", markdown)
        self.assertIn("## 3. Starred Projects (4)", markdown)
        self.assertIn("## 4. Followed Users (3)", markdown)
        self.assertIn("## 5. Recent Public Activity (5)", markdown)
        self.assertIn("## Data Collection Notes & Limitations", markdown)
        self.assertIn("- **Event types**: `PushEvent` (1), `WatchEvent` (1)", markdown)
        self.assertIn("2 commits to main", markdown)
        self.assertIn("merged PR #7: Fix parser edge case", markdown)
        self.assertIn("````json", markdown)
        self.assertIn('"following_users": 3', markdown)
        self.assertEqual(data["options"]["lang"], "en")

        # 个人资料
        self.assertIn("Security researcher &amp; tool builder", markdown)
        self.assertIn("Acme Lab", markdown)
        self.assertIn("Hong Kong", markdown)
        self.assertIn("https://alice.example", markdown)

        # 自己的项目：排除 fork，保留 5 个，按 pushed 倒序
        self.assertNotIn("alice/forked-lib", markdown)
        self.assertIn("6 public repositories in total; the table shows 5", markdown)
        self.assertIn("1 fork repository ignored", markdown)
        self.assertLess(markdown.index("alice/alpha"), markdown.index("alice/beta"))
        self.assertLess(markdown.index("alice/beta"), markdown.index("alice/gamma"))
        self.assertLess(markdown.index("alice/gamma"), markdown.index("alice/delta"))
        self.assertLess(markdown.index("alice/delta"), markdown.index("alice/epsilon"))
        self.assertIn("No description", markdown)
        self.assertIn("`security`, `automation`", markdown)

        # Star 项目：全部，按 Star 时间倒序
        self.assertLess(markdown.index("org/tool-a"), markdown.index("org/tool-b"))
        self.assertLess(markdown.index("org/tool-b"), markdown.index("org/tool-c"))
        self.assertLess(markdown.index("org/tool-c"), markdown.index("org/tool-d"))
        self.assertIn("Tool A for security workflows.", markdown)

        # 关注用户：名字 + 最新 3 个非 fork 项目
        self.assertIn("### 1. [Bob Builder (@bob)](https://github.com/bob)", markdown)
        self.assertIn("### 2. [Carol Coder (@carol)](https://github.com/carol)", markdown)
        self.assertIn("### 3. [Dave Debugger (@dave)](https://github.com/dave)", markdown)
        bob_section = markdown.split("### 1. [Bob Builder")[1].split("### 2. [Carol Coder")[0]
        self.assertIn("bob/zeta", bob_section)
        self.assertIn("bob/eta", bob_section)
        self.assertIn("bob/theta", bob_section)
        self.assertNotIn("bob/iota", bob_section)
        self.assertNotIn("bob/fork-recent", bob_section)
        self.assertLess(bob_section.index("bob/zeta"), bob_section.index("bob/eta"))
        self.assertLess(bob_section.index("bob/eta"), bob_section.index("bob/theta"))
        carol_section = markdown.split("### 2. [Carol Coder")[1].split("### 3. [Dave Debugger")[0]
        self.assertIn("carol/one", carol_section)
        self.assertIn("carol/two", carol_section)
        self.assertIn("carol/three", carol_section)
        self.assertNotIn("carol/fork-design", carol_section)

        # JSON 结构
        self.assertEqual(data["schema"], "github-user-dossier/v1")
        self.assertEqual(data["target"]["login"], "alice")
        self.assertIsNotNone(data["completed_at"])
        self.assertEqual(len(data["own_repos"]), 6)
        self.assertEqual(len(data["starred"]), 4)
        self.assertEqual(len(data["following"]), 3)
        self.assertTrue(all(entry["done"] for entry in data["following"]))
        self.assertEqual(data["summary"]["own_projects_listed"], 5)
        self.assertEqual(data["summary"]["fork_projects_ignored"], 1)
        self.assertEqual(data["summary"]["starred_projects"], 4)
        self.assertEqual(data["summary"]["following_users"], 3)
        self.assertEqual(data["summary"]["following_repos_listed"], 3 + 3 + 1)
        self.assertEqual(data["summary"]["following_profiles_failed"], 0)
        self.assertEqual(data["summary"]["following_repos_failed"], 0)
        self.assertEqual(data["api"]["requests"], len(self.mock.state.requests))

        # 分页：自己的仓库 3 页，Star 2 页，关注 2 页
        self.assertEqual(self.count_requests("/users/alice/repos"), 3)
        self.assertEqual(self.count_requests("/users/alice/starred"), 2)
        self.assertEqual(self.count_requests("/users/alice/following"), 2)
        for user in ("bob", "carol", "dave"):
            self.assertEqual(self.count_requests(f"/users/{user}"), 1)
        # bob 5 个仓库（含 1 个 fork）、每页 2 个：第 2 页已凑够 3 个非 fork → 2 页；
        # carol 4 个 → 2 页；dave 1 个 → 1 页
        self.assertEqual(self.count_requests("/users/bob/repos"), 2)
        self.assertEqual(self.count_requests("/users/carol/repos"), 2)
        self.assertEqual(self.count_requests("/users/dave/repos"), 1)

        # 凭证不落盘
        self.assertNotIn("test-token", markdown)
        self.assertNotIn("test-token", json.dumps(data, ensure_ascii=False))

        self.assertIn("Markdown written", result.stdout)
        self.assertIn("Done: @alice", result.stdout)

    def test_desc_chars_escaping_and_full_json_description(self) -> None:
        result, md_path = self.run_cli("--desc-chars", "70")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)

        # 原始 JSON 保留完整描述（包含换行）
        beta = next(repo for repo in data["own_repos"] if repo["name"] == "beta")
        self.assertIn("\nSecond line", beta["description"])
        self.assertIn("<script>", beta["description"])
        self.assertIn("pipe", beta["description"])

        # Markdown 中截断到 70 字符、换行折叠、特殊字符转义
        self.assertIn("Beta service. Second line with \\| pipe and \\*stars\\* and &lt;script&gt;", markdown)
        self.assertIn("…", markdown)
        # 不应出现未转义的表格分隔符片段
        self.assertNotIn("with | pipe", markdown)
        self.assertNotIn("<script>alert(1)</script>", markdown)
        # 简介截断后不应包含超出部分
        self.assertNotIn("very long tail used to test clipping", markdown)

    def test_include_forks_and_custom_following_repo_count(self) -> None:
        result, md_path = self.run_cli("--include-forks", "--following-repos", "1")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)

        self.assertIn("alice/forked-lib", markdown)
        self.assertIn("## 2. Own Public Projects (6)", markdown)
        bob_section = markdown.split("### 1. [Bob Builder")[1].split("### 2. [Carol Coder")[0]
        self.assertIn("bob/fork-recent", bob_section)
        self.assertIn("Fork", bob_section)
        self.assertNotIn("bob/zeta", bob_section)
        carol_section = markdown.split("### 2. [Carol Coder")[1].split("### 3. [Dave Debugger")[0]
        self.assertIn("carol/fork-design", carol_section)
        self.assertNotIn("carol/one", carol_section)
        self.assertEqual(data["summary"]["following_repos_per_user"], 1)
        self.assertTrue(data["summary"]["include_forks"])
        self.assertEqual(data["summary"]["fork_projects_ignored"], 0)
        self.assertEqual(data["summary"]["own_projects_listed"], 6)

    def test_no_following_profiles_saves_requests(self) -> None:
        result, md_path = self.run_cli("--no-following-profiles")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        self.assertEqual(self.count_requests("/users/bob"), 0)
        self.assertEqual(self.count_requests("/users/carol"), 0)
        self.assertEqual(self.count_requests("/users/dave"), 0)
        markdown = md_path.read_text(encoding="utf-8")
        self.assertIn("not fetched (`--no-following-profiles`)", markdown)
        data = self.read_json(md_path)
        self.assertIsNone(data["following"][0]["profile"])
        self.assertEqual(data["summary"]["following_profiles_failed"], 0)
        self.assertEqual(len(data["following"][0]["repos"]), 3)

    def test_following_errors_are_recorded_without_aborting(self) -> None:
        self.mock.state.missing_profiles.add("dave")
        self.mock.state.missing_repos.add("dave")
        result, md_path = self.run_cli()
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        dave = next(entry for entry in data["following"] if entry["login"] == "dave")
        self.assertIsNone(dave["profile"])
        self.assertIn("404", dave["profile_error"])
        self.assertIn("404", dave["repos_error"])
        self.assertTrue(dave["done"])
        self.assertIn("Profile fetch failed", markdown)
        self.assertIn("Latest public projects fetch failed", markdown)
        self.assertEqual(data["summary"]["following_profiles_failed"], 1)
        self.assertEqual(data["summary"]["following_repos_failed"], 1)
        self.assertIn("profile failures 1", markdown)
        self.assertIn("project fetch failures: 1", markdown)


class ResumeAndErrorTests(DossierCliTestCase):
    def test_rate_limit_checkpoint_then_resume(self) -> None:
        self.mock.state.rate_limit_on = ("profile", "bob")
        first, md_path = self.run_cli()
        self.assertEqual(first.returncode, 2, msg=first.stderr + first.stdout)
        self.assertIn("rate limit", first.stderr)
        self.assertIn("Checkpoint saved", first.stderr)
        self.assertFalse(md_path.exists())
        data_path = md_path.with_suffix(".json")
        self.assertTrue(data_path.exists())
        partial = json.loads(data_path.read_text(encoding="utf-8"))
        self.assertIsNone(partial["completed_at"])
        self.assertEqual(partial["profile"]["name"], "Alice Example")
        self.assertEqual(partial["profile"]["login"], "alice")
        self.assertEqual(len(partial["own_repos"]), 6)
        self.assertEqual(len(partial["starred"]), 4)
        self.assertEqual(len(partial["following"]), 3)
        bob = next(entry for entry in partial["following"] if entry["login"] == "bob")
        self.assertFalse(bob["done"])
        self.assertIsNone(bob["repos"])
        self.assertGreater(partial["api"]["requests"], 0)

        # 顶层数据不应在续跑时被重复请求
        top_counts_before = {
            path: self.count_requests(path)
            for path in ("/users/alice", "/users/alice/repos", "/users/alice/starred", "/users/alice/following")
        }
        first_requests = len(self.mock.state.requests)

        self.mock.state.rate_limit_on = None
        second, _ = self.run_cli("--resume")
        self.assertEqual(second.returncode, 0, msg=second.stderr + second.stdout)
        self.assertIn("Using checkpoint", second.stderr)
        self.assertTrue(md_path.exists())
        final = self.read_json(md_path)
        self.assertIsNotNone(final["completed_at"])
        self.assertTrue(all(entry["done"] for entry in final["following"]))
        self.assertEqual(final["following"][0]["profile"]["name"], "Bob Builder")
        self.assertEqual(final["summary"]["following_users"], 3)
        self.assertEqual(final["summary"]["following_profiles_failed"], 0)
        self.assertEqual(final["summary"]["following_repos_failed"], 0)
        for path, before in top_counts_before.items():
            self.assertEqual(self.count_requests(path), before, f"{path} 不应被重复请求")
        self.assertGreater(len(self.mock.state.requests), first_requests)
        # 累计请求数 = 两次运行请求数
        self.assertEqual(final["api"]["requests"], len(self.mock.state.requests))

        # 完成后再次 --resume：不再发请求，只重新渲染；完成时间、认证与配额信息不变，
        # 且输出文件逐字节稳定（即使此次没有提供 token）。
        requests_before = len(self.mock.state.requests)
        md_before = md_path.read_text(encoding="utf-8")
        json_before = md_path.with_suffix(".json").read_text(encoding="utf-8")
        completed_before = final["completed_at"]
        updated_before = final["updated_at"]
        api_before = dict(final["api"])

        third, _ = self.run_cli("--resume", token=None)
        self.assertEqual(third.returncode, 0, msg=third.stderr + third.stdout)
        self.assertEqual(len(self.mock.state.requests), requests_before)
        self.assertIn("Markdown written", third.stdout)
        self.assertIn("no GitHub API requests", third.stderr)

        after = self.read_json(md_path)
        self.assertEqual(after["completed_at"], completed_before)
        self.assertEqual(after["updated_at"], updated_before)
        self.assertEqual(after["api"], api_before)
        self.assertTrue(after["api"]["authenticated"])
        self.assertEqual(md_path.read_text(encoding="utf-8"), md_before)
        self.assertEqual(md_path.with_suffix(".json").read_text(encoding="utf-8"), json_before)

    def test_auth_failure_is_clear(self) -> None:
        self.mock.state.require_token = True
        result, md_path = self.run_cli(token=None)
        self.assertEqual(result.returncode, 1, msg=result.stderr + result.stdout)
        self.assertIn("authentication failed", result.stderr)
        self.assertIn("GITHUB_TOKEN", result.stderr)
        self.assertFalse(md_path.exists())
        self.assertEqual(self.count_requests("/users/alice"), 1)

    def test_target_not_found(self) -> None:
        result, md_path = self.run_cli(target="ghost")
        self.assertEqual(result.returncode, 1, msg=result.stderr + result.stdout)
        self.assertIn("404", result.stderr)
        self.assertFalse(md_path.exists())

    def test_resume_rejects_changed_options(self) -> None:
        first, _ = self.run_cli()
        self.assertEqual(first.returncode, 0, msg=first.stderr + first.stdout)
        requests_before = len(self.mock.state.requests)
        second, _ = self.run_cli("--resume", "--following-repos", "2")
        self.assertEqual(second.returncode, 1, msg=second.stderr + second.stdout)
        self.assertIn("collection options differ", second.stderr)
        third, _ = self.run_cli("--resume", "--events", "10")
        self.assertEqual(third.returncode, 1, msg=third.stderr + third.stdout)
        self.assertIn("collection options differ", third.stderr)
        self.assertIn("events", third.stderr)
        self.assertEqual(len(self.mock.state.requests), requests_before)

    def test_resume_rejects_wrong_target(self) -> None:
        first, md_path = self.run_cli()
        self.assertEqual(first.returncode, 0, msg=first.stderr + first.stdout)
        second, _ = self.run_cli("--resume", target="bob", output=md_path)
        self.assertEqual(second.returncode, 1, msg=second.stderr + second.stdout)
        self.assertIn("different user", second.stderr)


class LanguageTests(DossierCliTestCase):
    def run_help(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(CLI)] + list(args),
            cwd=str(self.temp.name),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            timeout=30,
        )

    def test_default_is_english(self) -> None:
        result, md_path = self.run_cli()
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        self.assertTrue(markdown.startswith("# GitHub User Dossier: Alice Example (@alice)"))
        self.assertIn("## 0. Overview (Quick Context for AI)", markdown)
        self.assertIn("- **Account**: Alice Example (@alice)", markdown)
        self.assertEqual(data["options"]["lang"], "en")
        self.assertIn("Markdown written", result.stdout)
        self.assertNotIn("Markdown 已生成", result.stdout)
        self.assertNotIn("## 0. 速览", markdown)

    def test_chinese_mode_markdown_json_and_console(self) -> None:
        result, md_path = self.run_cli("--lang", "zh")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)

        self.assertTrue(markdown.startswith("# GitHub 用户画像素材：Alice Example（@alice）"))
        self.assertIn("## 0. 速览（给 AI 的快速上下文）", markdown)
        self.assertIn("## 1. 个人资料", markdown)
        self.assertIn("## 2. 他自己的公开项目（5）", markdown)
        self.assertIn("## 3. Star 过的项目（4）", markdown)
        self.assertIn("## 4. 关注的用户（3）", markdown)
        self.assertIn("## 5. 最近公开动态（5）", markdown)
        self.assertIn("## 数据采集说明与局限", markdown)
        self.assertIn("| 简介 | Security researcher &amp; tool builder", markdown)
        self.assertIn("- **最新公开项目**（3 个；按 **最近推送** 倒序，排除 Fork）：", markdown)
        self.assertIn("主要语言（自己的项目）", markdown)
        self.assertIn("（无简介）", markdown)
        self.assertIn("向 main 推送 2 个提交", markdown)
        self.assertEqual(data["options"]["lang"], "zh")
        self.assertIn("Markdown 已生成", result.stdout)
        self.assertIn("采集完成：@alice", result.stdout)
        self.assertIn("使用 GitHub Token", result.stderr)
        self.assertNotIn("Markdown written", result.stdout)
        self.assertNotIn("## 0. Overview", markdown)

    def test_bilingual_mode_is_english_first_with_chinese_auxiliary(self) -> None:
        result, md_path = self.run_cli("--lang", "both")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)

        # English title/headings stay primary; Chinese is an italic subtitle.
        self.assertTrue(markdown.startswith("# GitHub User Dossier: Alice Example (@alice)"))
        self.assertIn("*GitHub 用户画像素材：Alice Example（@alice）*", markdown)
        self.assertIn("## 0. Overview (Quick Context for AI)", markdown)
        self.assertIn("*0. 速览（给 AI 的快速上下文）*", markdown)
        self.assertIn("## 1. Profile", markdown)
        self.assertIn("*1. 个人资料*", markdown)
        self.assertIn("- **Account / 账号**: Alice Example (@alice)", markdown)
        self.assertIn("- **Following / 关注用户**: 3 followed users", markdown)
        self.assertIn("| Field / 字段 | Value / 内容 |", markdown)
        self.assertIn("| Bio / 简介 | Security researcher &amp; tool builder", markdown)
        self.assertIn("- **Stats / 资料**: Followers 50 · Public repos 5", markdown)
        self.assertIn("| Project / 项目 | Description / 简介 | Language / 语言 |", markdown)
        self.assertIn("- **Technical interests / 技术兴趣**:", markdown)
        self.assertIn("  - 中文：对比“自己的项目”与“Star 项目”", markdown)
        self.assertIn("- **GitHub API requests / GitHub API 请求**:", markdown)
        self.assertIn("  - 中文：", markdown)
        self.assertIn("*5. 最近公开动态（5）*", markdown)
        self.assertIn("2 commits to main / 向 main 推送 2 个提交", markdown)
        self.assertIn("*中文：本文档由程序自动生成", markdown)
        self.assertIn("`lang=both`", markdown)
        self.assertEqual(data["options"]["lang"], "both")

        # Console messages stay English in `both` mode.
        self.assertIn("Markdown written", result.stdout)
        self.assertIn("Done: @alice", result.stdout)
        self.assertIn("Using GitHub token", result.stderr)
        self.assertNotIn("Markdown 已生成", result.stdout)

    def test_help_is_english_by_default_and_chinese_on_request(self) -> None:
        english = self.run_help("--help")
        self.assertEqual(english.returncode, 0, msg=english.stderr)
        self.assertIn("Examples:", english.stdout)
        self.assertIn("Language (English is the standard; Chinese is auxiliary):", english.stdout)
        self.assertIn("--lang {en,zh,both}", english.stdout)
        self.assertIn("both  Bilingual Markdown", english.stdout)
        self.assertNotIn("示例：", english.stdout)

        chinese = self.run_help("--lang", "zh", "--help")
        self.assertEqual(chinese.returncode, 0, msg=chinese.stderr)
        self.assertIn("示例：", chinese.stdout)
        self.assertIn("语言（英文为标准，中文为辅助）：", chinese.stdout)
        self.assertIn("--lang {en,zh,both}", chinese.stdout)
        self.assertIn("both  双语 Markdown", chinese.stdout)
        self.assertNotIn("Examples:", chinese.stdout)

        # Help language detection also works when --lang comes after --help.
        chinese_after = self.run_help("--help", "--lang", "zh")
        self.assertEqual(chinese_after.returncode, 0, msg=chinese_after.stderr)
        self.assertIn("示例：", chinese_after.stdout)

    def test_resume_completed_with_other_language_does_not_refetch(self) -> None:
        first, md_path = self.run_cli()
        self.assertEqual(first.returncode, 0, msg=first.stderr + first.stdout)
        requests_before = len(self.mock.state.requests)
        before = self.read_json(md_path)
        english_md = md_path.read_text(encoding="utf-8")

        # Switching presentation language is allowed on a completed checkpoint:
        # zero API requests, same snapshot metadata, re-rendered Markdown.
        second, _ = self.run_cli("--resume", "--lang", "both", token=None)
        self.assertEqual(second.returncode, 0, msg=second.stderr + second.stdout)
        self.assertEqual(len(self.mock.state.requests), requests_before)
        self.assertIn("no GitHub API requests", second.stderr)
        both_md = md_path.read_text(encoding="utf-8")
        both = self.read_json(md_path)
        self.assertIn("# GitHub User Dossier: Alice Example (@alice)", both_md)
        self.assertIn("*0. 速览（给 AI 的快速上下文）*", both_md)
        self.assertNotEqual(both_md, english_md)
        self.assertEqual(both["options"]["lang"], "both")
        self.assertEqual(both["completed_at"], before["completed_at"])
        self.assertEqual(both["updated_at"], before["updated_at"])
        self.assertEqual(both["api"], before["api"])
        self.assertTrue(both["api"]["authenticated"])

        third, _ = self.run_cli("--resume", "--lang", "zh", token=None)
        self.assertEqual(third.returncode, 0, msg=third.stderr + third.stdout)
        self.assertEqual(len(self.mock.state.requests), requests_before)
        zh_md = md_path.read_text(encoding="utf-8")
        zh = self.read_json(md_path)
        self.assertTrue(zh_md.startswith("# GitHub 用户画像素材：Alice Example（@alice）"))
        self.assertEqual(zh["options"]["lang"], "zh")
        self.assertEqual(zh["completed_at"], before["completed_at"])
        self.assertEqual(zh["api"], before["api"])

    def test_resume_legacy_v1_0_checkpoint(self) -> None:
        first, md_path = self.run_cli()
        self.assertEqual(first.returncode, 0, msg=first.stderr + first.stdout)
        json_path = md_path.with_suffix(".json")
        legacy = self.read_json(md_path)
        legacy["version"] = "1.0.0"
        legacy["options"].pop("lang", None)  # v1.0.x checkpoints had no options.lang
        legacy["options"].pop("events", None)  # ...and no options.events / activity
        for key in ("activity", "activity_error", "activity_fetched_at", "changes"):
            legacy.pop(key, None)
        json_path.write_text(json.dumps(legacy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        requests_before = len(self.mock.state.requests)
        completed_before = legacy["completed_at"]
        api_before = dict(legacy["api"])

        second, _ = self.run_cli("--resume", "--lang", "both", token=None)
        self.assertEqual(second.returncode, 0, msg=second.stderr + second.stdout)
        self.assertEqual(len(self.mock.state.requests), requests_before)
        markdown = md_path.read_text(encoding="utf-8")
        after = self.read_json(md_path)
        self.assertIn("# GitHub User Dossier: Alice Example (@alice)", markdown)
        self.assertIn("*0. 速览（给 AI 的快速上下文）*", markdown)
        self.assertIn("## 5. Recent Public Activity (0)", markdown)
        self.assertIn("Legacy checkpoint", markdown)
        self.assertEqual(after["options"]["lang"], "both")
        self.assertEqual(after["options"]["events"], 30)
        self.assertIsNone(after["activity"])
        self.assertEqual(after["completed_at"], completed_before)
        self.assertEqual(after["api"], api_before)
        self.assertEqual(after["version"], "1.0.0")

    def test_resume_incomplete_legacy_checkpoint_collects_activity(self) -> None:
        # Interrupt before the first followed user; the v2 run has already fetched activity.
        self.mock.state.rate_limit_on = ("profile", "bob")
        first, md_path = self.run_cli()
        self.assertEqual(first.returncode, 2, msg=first.stderr + first.stdout)
        self.mock.state.rate_limit_on = None

        # Rewrite the checkpoint as a v1.1-era incomplete one: no lang, no events/activity.
        json_path = md_path.with_suffix(".json")
        legacy = self.read_json(md_path)
        self.assertIsNotNone(legacy["activity"])
        legacy["version"] = "1.1.0"
        legacy["completed_at"] = None
        legacy["options"].pop("lang", None)
        legacy["options"].pop("events", None)
        for key in ("activity", "activity_error", "activity_fetched_at", "changes"):
            legacy.pop(key, None)
        json_path.write_text(
            json.dumps(legacy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        events_before = self.count_requests("/users/alice/events/public")

        # Under the 2.0 default, resuming an incomplete legacy checkpoint also fetches activity.
        second, _ = self.run_cli("--resume")
        self.assertEqual(second.returncode, 0, msg=second.stderr + second.stdout)
        after = self.read_json(md_path)
        self.assertEqual(after["options"]["events"], 30)
        self.assertEqual(len(after["activity"]), 5)
        self.assertIsNotNone(after["activity_fetched_at"])
        # The mock paginates 2 items per page, so 5 events take 3 page requests.
        self.assertEqual(self.count_requests("/users/alice/events/public"), events_before + 3)
        self.assertTrue(all(entry["done"] for entry in after["following"]))
        self.assertEqual(after["version"], "1.1.0")

    def test_resume_incomplete_can_switch_language(self) -> None:
        self.mock.state.rate_limit_on = ("profile", "bob")
        first, md_path = self.run_cli()
        self.assertEqual(first.returncode, 2, msg=first.stderr + first.stdout)
        self.assertIn("rate limit", first.stderr)
        self.mock.state.rate_limit_on = None

        # Presentation language is not a fetch option: continuing in Chinese is allowed.
        second, _ = self.run_cli("--resume", "--lang", "zh")
        self.assertEqual(second.returncode, 0, msg=second.stderr + second.stdout)
        self.assertIn("使用断点", second.stderr)
        self.assertIn("Markdown 已生成", second.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        self.assertTrue(markdown.startswith("# GitHub 用户画像素材：Alice Example（@alice）"))
        self.assertEqual(data["options"]["lang"], "zh")
        self.assertTrue(all(entry["done"] for entry in data["following"]))
        # Top-level data was already collected before the rate limit; it is not fetched again.
        self.assertEqual(self.count_requests("/users/alice"), 1)
        self.assertEqual(self.count_requests("/users/alice/starred"), 2)

    def test_chinese_console_errors_are_localized(self) -> None:
        self.mock.state.require_token = True
        result, md_path = self.run_cli("--lang", "zh", token=None)
        self.assertEqual(result.returncode, 1, msg=result.stderr + result.stdout)
        self.assertIn("认证失败", result.stderr)
        self.assertIn("GITHUB_TOKEN", result.stderr)
        self.assertNotIn("authentication failed", result.stderr)
        self.assertFalse(md_path.exists())

    def test_invalid_language_is_rejected(self) -> None:
        result = self.run_help("demo-user", "--lang", "fr")
        self.assertEqual(result.returncode, 2)
        self.assertIn("invalid choice", result.stderr)
        # Python 3.12 formats choices without quotes; newer versions quote them.
        self.assertRegex(result.stderr, r"choose from .*en.*zh.*both")


class ActivityTests(DossierCliTestCase):
    def test_custom_event_count_and_disabled(self) -> None:
        result, md_path = self.run_cli("--events", "2")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        self.assertEqual(data["options"]["events"], 2)
        self.assertEqual(
            [event["type"] for event in data["activity"]],
            ["PushEvent", "WatchEvent"],
        )
        self.assertEqual(data["activity"][0]["repo"], "alice/alpha")
        self.assertEqual(data["activity"][0]["meta"], {"commits": 2, "ref": "main"})
        self.assertIn("## 5. Recent Public Activity (2)", markdown)
        self.assertIn("2 commits to main", markdown)
        self.assertIn("starred the repository", markdown)
        self.assertEqual(self.count_requests("/users/alice/events/public"), 1)

        disabled_result, disabled_path = self.run_cli(
            "--events", "0", output=self.out_dir / "disabled.md"
        )
        self.assertEqual(disabled_result.returncode, 0, msg=disabled_result.stderr)
        disabled_md = disabled_path.read_text(encoding="utf-8")
        disabled = self.read_json(disabled_path)
        self.assertEqual(disabled["options"]["events"], 0)
        self.assertIsNone(disabled["activity"])
        self.assertNotIn("Recent Public Activity", disabled_md)
        self.assertIn("## Data Collection Notes & Limitations", disabled_md)
        self.assertEqual(self.count_requests("/users/alice/events/public"), 1)

    def test_events_failure_is_non_fatal(self) -> None:
        self.mock.state.missing_events.add("alice")
        result, md_path = self.run_cli()
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        self.assertEqual(data["activity"], [])
        self.assertIn("404", data["activity_error"])
        self.assertIsNotNone(data["activity_fetched_at"])
        self.assertIsNotNone(data["completed_at"])
        self.assertEqual(len(data["following"]), 3)
        self.assertIn("## 5. Recent Public Activity (0)", markdown)
        self.assertIn("Activity fetch failed", markdown)
        self.assertTrue(md_path.with_suffix(".json").exists())

    def test_events_empty_result(self) -> None:
        self.mock.state.events["alice"] = []
        result, md_path = self.run_cli()
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        self.assertEqual(data["activity"], [])
        self.assertIsNone(data["activity_error"])
        self.assertIsNotNone(data["activity_fetched_at"])
        self.assertIn("## 5. Recent Public Activity (0)", markdown)
        self.assertIn("No recent public events were returned by the API.", markdown)
        self.assertEqual(self.count_requests("/users/alice/events/public"), 1)

    def test_events_rate_limit_checkpoint_then_resume(self) -> None:
        self.mock.state.rate_limit_on = ("events", "alice")
        first, md_path = self.run_cli()
        self.assertEqual(first.returncode, 2, msg=first.stderr + first.stdout)
        self.assertIn("rate limit", first.stderr)
        data_path = md_path.with_suffix(".json")
        partial = json.loads(data_path.read_text(encoding="utf-8"))
        self.assertIsNone(partial["completed_at"])
        self.assertIsNone(partial["activity"])
        self.assertEqual(len(partial["following"]), 3)
        self.assertFalse(any(entry["done"] for entry in partial["following"]))

        self.mock.state.rate_limit_on = None
        second, _ = self.run_cli("--resume")
        self.assertEqual(second.returncode, 0, msg=second.stderr + second.stdout)
        final = self.read_json(md_path)
        self.assertEqual(len(final["activity"]), 5)
        self.assertIsNotNone(final["completed_at"])
        self.assertTrue(all(entry["done"] for entry in final["following"]))
        # Top-level data is not refetched after the checkpoint.
        self.assertEqual(self.count_requests("/users/alice"), 1)
        self.assertEqual(self.count_requests("/users/alice/starred"), 2)
        # 1 rate-limited events request + 3 pages on resume (mock pages are 2 events each).
        self.assertEqual(self.count_requests("/users/alice/events/public"), 4)


class CompareTests(DossierCliTestCase):
    def baseline(self) -> Tuple[Dict[str, Any], Path]:
        first, md_path = self.run_cli()
        self.assertEqual(first.returncode, 0, msg=first.stderr + first.stdout)
        return self.read_json(md_path), md_path

    def mutate_mock(self) -> None:
        state = self.mock.state
        state.profiles["alice"]["bio"] = "Updated bio."
        state.profiles["alice"]["followers"] = 13
        for repo in state.repos["alice"]:
            if repo["name"] == "alpha":
                repo["description"] = "Alpha toolkit v2."
                repo["stargazers_count"] = 50
        state.repos["alice"] = [
            repo for repo in state.repos["alice"] if repo["name"] != "epsilon"
        ]
        state.repos["alice"].append(
            make_repo(
                "alice",
                "zeta-new",
                description="New project",
                topics=["ai"],
                language="Python",
                stars=2,
                forks=1,
                created="2026-12-21T00:00:00Z",
                pushed="2026-12-29T00:00:00Z",
            )
        )
        state.starred = [
            item for item in state.starred if item["repo"]["name"] != "tool-d"
        ]
        state.starred.append(
            {
                "starred_at": "2026-12-29T00:00:00Z",
                "repo": make_repo(
                    "org",
                    "tool-e",
                    description="Tool E for AI.",
                    topics=["ai"],
                    language="Python",
                    stars=10,
                    forks=0,
                    pushed="2026-12-28T00:00:00Z",
                ),
            }
        )
        state.following = ["bob", "carol", "erin"]
        state.profiles["erin"] = {
            "login": "erin",
            "id": 1005,
            "name": "Erin Engineer",
            "bio": "New follow.",
            "company": "ErinCo",
            "location": "Oslo",
            "public_repos": 1,
            "followers": 5,
            "following": 0,
            "created_at": "2022-01-01T00:00:00Z",
            "updated_at": "2026-12-01T00:00:00Z",
            "html_url": "https://github.com/erin",
            "type": "User",
        }
        state.repos["erin"] = [
            make_repo(
                "erin",
                "only",
                description="Only project",
                language="Python",
                stars=1,
                forks=0,
                created="2026-01-01T00:00:00Z",
                pushed="2026-12-27T00:00:00Z",
            )
        ]

    def test_compare_detects_changes_and_writes_section_and_json(self) -> None:
        baseline, md_path = self.baseline()
        json_path = md_path.with_suffix(".json")
        self.mutate_mock()

        # The baseline path is read before a --refresh overwrites it.
        result, _ = self.run_cli("--refresh", "--compare", str(json_path))
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        changes = data["changes"]

        self.assertEqual(changes["compared_with"]["login"], "alice")
        self.assertTrue(changes["has_changes"])
        self.assertEqual(changes["compared_with"]["completed_at"], baseline["completed_at"])
        self.assertEqual(
            changes["counts"]["followers"],
            {"before": 12, "after": 13, "delta": 1},
        )
        self.assertEqual(
            [item["full_name"] for item in changes["own_repos"]["added"]],
            ["alice/zeta-new"],
        )
        self.assertEqual(
            [item["full_name"] for item in changes["own_repos"]["removed"]],
            ["alice/epsilon"],
        )
        updated = {item["full_name"]: item["changes"] for item in changes["own_repos"]["updated"]}
        self.assertIn("alice/alpha", updated)
        self.assertEqual(
            updated["alice/alpha"]["stargazers_count"],
            {"from": 42, "to": 50},
        )
        self.assertEqual(
            updated["alice/alpha"]["description"],
            {"from": "Alpha toolkit for security automation.", "to": "Alpha toolkit v2."},
        )
        self.assertEqual(
            [item["full_name"] for item in changes["starred"]["added"]],
            ["org/tool-e"],
        )
        self.assertEqual(
            [item["full_name"] for item in changes["starred"]["removed"]],
            ["org/tool-d"],
        )
        self.assertEqual(
            [item["login"] for item in changes["following"]["added"]], ["erin"]
        )
        self.assertEqual(
            [item["login"] for item in changes["following"]["removed"]], ["dave"]
        )
        self.assertEqual(
            set(changes["profile"]["changed"].keys()),
            {"bio", "followers"},
        )

        # Markdown: new compare section before the unnumbered notes section.
        self.assertIn("## 6. Changes Since Previous Snapshot", markdown)
        self.assertIn("- **Followers**: 12 → 13 (+1)", markdown)
        self.assertIn("- **Profile changes**:", markdown)
        self.assertIn("- **Own repositories**:", markdown)
        self.assertIn("- **Starred repositories**:", markdown)
        self.assertIn("- **Followed users**:", markdown)
        self.assertIn("  - **Added**: [alice/zeta-new]", markdown)
        self.assertIn("  - **Removed**: [alice/epsilon]", markdown)
        self.assertIn("org/tool-e", markdown)
        self.assertIn("@erin", markdown)
        self.assertIn("@dave", markdown)
        self.assertLess(
            markdown.index("## 6. Changes Since Previous Snapshot"),
            markdown.index("## Data Collection Notes & Limitations"),
        )

    def test_compare_identical_on_completed_resume_zero_requests(self) -> None:
        baseline, md_path = self.baseline()
        json_path = md_path.with_suffix(".json")
        requests_before = len(self.mock.state.requests)
        result, _ = self.run_cli(
            "--resume", "--compare", str(json_path), token=None
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        self.assertEqual(len(self.mock.state.requests), requests_before)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        self.assertFalse(data["changes"]["has_changes"])
        self.assertIn("## 6. Changes Since Previous Snapshot", markdown)
        self.assertIn("No changes detected", markdown)
        self.assertEqual(data["completed_at"], baseline["completed_at"])
        self.assertEqual(data["api"], baseline["api"])

    def test_compare_chinese_and_language_switch(self) -> None:
        baseline, md_path = self.baseline()
        json_path = md_path.with_suffix(".json")
        requests_before = len(self.mock.state.requests)
        result, _ = self.run_cli(
            "--resume", "--lang", "zh", "--compare", str(json_path), token=None
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        self.assertEqual(len(self.mock.state.requests), requests_before)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        self.assertIn("## 6. 与上一次快照相比的变化", markdown)
        self.assertIn("未检测到变化", markdown)
        self.assertIn("## 数据采集说明与局限", markdown)
        self.assertEqual(data["options"]["lang"], "zh")
        self.assertEqual(data["completed_at"], baseline["completed_at"])

    def test_compare_validation_errors_do_not_call_api(self) -> None:
        baseline, md_path = self.baseline()
        json_path = md_path.with_suffix(".json")
        requests_before = len(self.mock.state.requests)

        wrong_user = dict(baseline)
        wrong_user["target"] = {"login": "bob", "url": "https://github.com/bob"}
        wrong_path = self.out_dir / "wrong-user.json"
        wrong_path.write_text(json.dumps(wrong_user, ensure_ascii=False), encoding="utf-8")
        result, _ = self.run_cli("--refresh", "--compare", str(wrong_path))
        self.assertEqual(result.returncode, 1, msg=result.stderr + result.stdout)
        self.assertIn("different user", result.stderr)

        incomplete = dict(baseline)
        incomplete["completed_at"] = None
        incomplete_path = self.out_dir / "incomplete.json"
        incomplete_path.write_text(
            json.dumps(incomplete, ensure_ascii=False), encoding="utf-8"
        )
        result, _ = self.run_cli("--refresh", "--compare", str(incomplete_path))
        self.assertEqual(result.returncode, 1, msg=result.stderr + result.stdout)
        self.assertIn("incomplete", result.stderr)

        result, _ = self.run_cli(
            "--refresh", "--compare", str(self.out_dir / "does-not-exist.json")
        )
        self.assertEqual(result.returncode, 1, msg=result.stderr + result.stdout)
        self.assertIn("Cannot read comparison snapshot", result.stderr)
        self.assertEqual(len(self.mock.state.requests), requests_before)

    def test_compare_bilingual_with_brief(self) -> None:
        baseline, md_path = self.baseline()
        json_path = md_path.with_suffix(".json")
        self.mutate_mock()
        result, _ = self.run_cli(
            "--refresh", "--lang", "both", "--compare", str(json_path), "--brief"
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        brief = (self.out_dir / "alice.brief.md").read_text(encoding="utf-8")
        self.assertIn("## 6. Changes Since Previous Snapshot", markdown)
        self.assertIn("*6. 与上一次快照相比的变化*", markdown)
        self.assertIn("**Followers / 关注者**: 12 → 13 (+1)", markdown)
        self.assertIn("**Profile changes / 资料变化**", markdown)
        self.assertIn("**Added / 新增**", markdown)
        self.assertIn("Changes since previous snapshot / 与上一次快照相比", brief)
        self.assertIn("Followers +1", brief)
        data = self.read_json(md_path)
        self.assertEqual(data["options"]["lang"], "both")
        self.assertTrue(data["changes"]["has_changes"])
        self.assertEqual(len(data["activity"]), 5)


class BriefAndCliTests(DossierCliTestCase):
    def test_brief_written_and_compact(self) -> None:
        result, md_path = self.run_cli("--brief")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        brief_path = self.out_dir / "alice.brief.md"
        self.assertTrue(brief_path.exists())
        brief = brief_path.read_text(encoding="utf-8")
        full = md_path.read_text(encoding="utf-8")
        self.assertTrue(brief.startswith("# GitHub User Brief: Alice Example (@alice)"))
        self.assertIn("## Own projects (5)", brief)
        self.assertIn("## Starred signals", brief)
        self.assertIn("## Following signals", brief)
        self.assertIn("## Recent public activity (5)", brief)
        self.assertIn("## Caveats", brief)
        self.assertIn("org/tool-a", brief)
        self.assertIn("bob", brief)
        self.assertIn("Most-starred bookmarks", brief)
        self.assertIn("Compact digest", brief)
        self.assertLess(len(brief), len(full))
        self.assertIn("Brief written", result.stdout)
        self.assertIn("Compact digest", brief)
        # The brief does not duplicate the full per-user repository list.
        self.assertNotIn("bob/zeta", brief)

    def test_brief_chinese_and_resume_bilingual_zero_requests(self) -> None:
        first, md_path = self.run_cli("--lang", "zh", "--brief")
        self.assertEqual(first.returncode, 0, msg=first.stderr + first.stdout)
        brief_path = self.out_dir / "alice.brief.md"
        brief = brief_path.read_text(encoding="utf-8")
        self.assertTrue(brief.startswith("# GitHub 用户简报：Alice Example（@alice）"))
        self.assertIn("## 自己的项目（5）", brief)
        self.assertIn("## 最近公开动态（5）", brief)
        self.assertIn("## 注意事项", brief)

        requests_before = len(self.mock.state.requests)
        second, _ = self.run_cli(
            "--resume", "--lang", "both", "--brief", token=None
        )
        self.assertEqual(second.returncode, 0, msg=second.stderr + second.stdout)
        self.assertEqual(len(self.mock.state.requests), requests_before)
        self.assertIn("no GitHub API requests", second.stderr)
        brief = brief_path.read_text(encoding="utf-8")
        self.assertIn("# GitHub User Brief: Alice Example (@alice)", brief)
        self.assertIn("*GitHub 用户简报：Alice Example（@alice）*", brief)
        self.assertIn("## Own projects (5)", brief)
        self.assertIn("*自己的项目（5）*", brief)
        self.assertIn("中文：", brief)
        self.assertEqual(self.read_json(md_path)["options"]["lang"], "both")

    def test_quiet_and_stdout_modes(self) -> None:
        quiet, md_path = self.run_cli("--quiet")
        self.assertEqual(quiet.returncode, 0, msg=quiet.stderr + quiet.stdout)
        self.assertEqual(quiet.stderr, "")
        self.assertIn("Markdown written", quiet.stdout)
        self.assertTrue(md_path.exists())

        piped = self.out_dir / "pipe.md"
        result, path = self.run_cli(
            "--stdout", "--quiet", "--brief", output=piped
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        self.assertEqual(result.stderr, "")
        self.assertTrue(
            result.stdout.startswith("# GitHub User Dossier: Alice Example (@alice)")
        )
        self.assertEqual(result.stdout, path.read_text(encoding="utf-8"))
        self.assertNotIn("Markdown written", result.stdout)
        self.assertTrue((self.out_dir / "pipe.brief.md").exists())
        self.assertTrue(path.with_suffix(".json").exists())

    def test_quiet_keeps_errors(self) -> None:
        self.mock.state.rate_limit_on = ("profile", "bob")
        result, _ = self.run_cli("--quiet")
        self.assertEqual(result.returncode, 2, msg=result.stderr + result.stdout)
        self.assertIn("rate limit", result.stderr)
        self.assertIn("Checkpoint saved", result.stderr)


class EditionTests(DossierCliTestCase):
    """The three standalone scripts in the repository root are fixed-language."""

    def run_edition(self, name: str, *extra: str, **kwargs: Any) -> Tuple[subprocess.CompletedProcess, Path]:
        return self.run_cli(*extra, cli_path=ROOT / name, **kwargs)

    def help_edition(self, name: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(ROOT / name), "--help"],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )

    def test_english_edition_is_fixed_english(self) -> None:
        result, md_path = self.run_edition("gh_user_dossier.py")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        self.assertIn("# GitHub User Dossier: Alice Example (@alice)", markdown)
        self.assertNotIn("# GitHub 用户画像素材", markdown)
        self.assertNotIn("账号创建", markdown)
        self.assertIn("Markdown written:", result.stdout)
        self.assertEqual(data["options"]["lang"], "en")

        help_result = self.help_edition("gh_user_dossier.py")
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("English-only edition", help_result.stdout)
        self.assertIn("--events EVENTS", help_result.stdout)
        self.assertNotIn("--lang {en,zh,both}", help_result.stdout)

        bad = subprocess.run(
            [sys.executable, str(ROOT / "gh_user_dossier.py"), "demo-user", "--lang", "zh", "--no-gh-cli"],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(bad.returncode, 2)
        self.assertIn("unrecognized arguments: --lang zh", bad.stderr)

    def test_chinese_edition_is_fixed_chinese(self) -> None:
        result, md_path = self.run_edition("gh_user_dossier.zh-CN.py")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        self.assertTrue(markdown.startswith("# GitHub 用户画像素材：Alice Example（@alice）"))
        self.assertNotIn("# GitHub User Dossier: Alice Example", markdown)
        self.assertIn("Markdown 已生成", result.stdout)
        self.assertEqual(data["options"]["lang"], "zh")

        help_result = self.help_edition("gh_user_dossier.zh-CN.py")
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("版本说明：本脚本是中文版", help_result.stdout)
        self.assertIn("--events EVENTS", help_result.stdout)
        self.assertNotIn("--lang {en,zh,both}", help_result.stdout)

    def test_bilingual_edition_is_fixed_bilingual(self) -> None:
        result, md_path = self.run_edition("gh_user_dossier.bilingual.py")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        markdown = md_path.read_text(encoding="utf-8")
        data = self.read_json(md_path)
        self.assertIn("# GitHub User Dossier: Alice Example (@alice)", markdown)
        self.assertIn("*GitHub 用户画像素材：Alice Example（@alice）*", markdown)
        self.assertIn("## 0. Overview (Quick Context for AI)", markdown)
        self.assertIn("*0. 速览（给 AI 的快速上下文）*", markdown)
        self.assertIn("Markdown written:", result.stdout)
        self.assertEqual(data["options"]["lang"], "both")

        help_result = self.help_edition("gh_user_dossier.bilingual.py")
        self.assertEqual(help_result.returncode, 0)
        self.assertIn("Bilingual edition", help_result.stdout)
        self.assertIn("--events EVENTS", help_result.stdout)
        self.assertNotIn("--lang {en,zh,both}", help_result.stdout)


class RawDataTests(DossierCliTestCase):
    """--raw writes untrimmed GitHub API objects to a separate sidecar."""

    def raw_path(self, md_path: Path) -> Path:
        return md_path.with_suffix(".raw.json")

    def read_raw(self, md_path: Path) -> Dict[str, Any]:
        return json.loads(self.raw_path(md_path).read_text(encoding="utf-8"))

    def test_raw_export_contains_untrimmed_api_objects(self) -> None:
        result, md_path = self.run_cli("--raw")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        self.assertIn("Raw data written:", result.stdout)
        data = self.read_json(md_path)
        raw_path = self.raw_path(md_path)
        self.assertTrue(raw_path.exists())
        raw = self.read_raw(md_path)

        self.assertEqual(raw["schema"], "github-user-dossier-raw/v1")
        self.assertEqual(raw["version"], "2.2.0")
        self.assertEqual(raw["tool"], "github-user-dossier 2.2.0")
        self.assertEqual(raw["target"]["login"], "alice")
        self.assertIsNotNone(raw["completed_at"])
        self.assertIn("Untrimmed GitHub REST API", raw["about"]["description"])
        self.assertEqual(
            raw["related_files"],
            {
                "markdown": md_path.name,
                "dossier_json": md_path.with_suffix(".json").name,
                "brief": None,
            },
        )
        self.assertEqual(raw["warnings"], [])
        self.assertEqual(raw["api"], data["api"])
        self.assertEqual(raw["api"]["requests"], len(self.mock.state.requests))

        # The standard dossier JSON stays trimmed and does not embed raw data.
        self.assertEqual(data["schema"], "github-user-dossier/v1")
        self.assertNotIn("raw", data)
        self.assertNotIn("raw", data["options"])
        self.assertNotIn("node_id", data["profile"])
        self.assertNotIn("node_id", data["own_repos"][0])
        self.assertNotIn("node_id", data["starred"][0]["repo"])

        # Full profile and all own repositories (including the fork).
        self.assertEqual(raw["profile"]["login"], "alice")
        self.assertEqual(raw["profile"]["node_id"], "MDQ6VXNlcj1001")
        self.assertFalse(raw["profile"]["site_admin"])
        self.assertEqual(
            {repo["name"] for repo in raw["own_repos"]},
            {"forked-lib", "alpha", "beta", "gamma", "delta", "epsilon"},
        )
        self.assertTrue(any(repo["fork"] for repo in raw["own_repos"]))
        self.assertTrue(all("node_id" in repo and "forks_url" in repo for repo in raw["own_repos"]))

        # Full starred repository objects with star timestamps.
        self.assertEqual([item["repo"]["name"] for item in raw["starred"]], ["tool-a", "tool-b", "tool-c", "tool-d"])
        self.assertEqual(raw["starred"][0]["starred_at"], "2026-12-15T00:00:00Z")
        self.assertIn("node_id", raw["starred"][0]["repo"])
        self.assertIn("forks_url", raw["starred"][0]["repo"])

        # Full following user objects, not just login + html_url.
        self.assertEqual([item["login"] for item in raw["following"]], ["bob", "carol", "dave"])
        self.assertIn("node_id", raw["following"][0])
        self.assertFalse(raw["following"][0]["site_admin"])

        # Full followed-user profiles and selected raw repositories.
        self.assertEqual(set(raw["followed_users"]), {"bob", "carol", "dave"})
        bob = raw["followed_users"]["bob"]
        self.assertTrue(bob["done"])
        self.assertEqual(bob["profile"]["login"], "bob")
        self.assertEqual(bob["profile"]["node_id"], "MDQ6VXNlcj1002")
        self.assertEqual([repo["name"] for repo in bob["repos"]], ["zeta", "eta", "theta"])
        self.assertTrue(all("node_id" in repo and not repo["fork"] for repo in bob["repos"]))
        self.assertEqual(len(raw["followed_users"]["carol"]["repos"]), 3)
        self.assertEqual([repo["name"] for repo in raw["followed_users"]["dave"]["repos"]], ["solo"])

        # Raw activity keeps event IDs and the complete payload; trimmed activity does not.
        self.assertEqual(len(raw["activity"]), 5)
        self.assertEqual(len(raw["activity"]), len(data["activity"]))
        self.assertEqual(raw["activity"][0]["id"], "evt-1")
        self.assertEqual(raw["activity"][0]["payload"]["commits"], [{"message": "one"}, {"message": "two"}])
        self.assertNotIn("id", data["activity"][0])
        self.assertNotIn("payload", data["activity"][0])

        self.assertEqual(
            raw["counts"],
            {
                "own_repos_all": 6,
                "own_repos_non_fork": 5,
                "starred_repos": 4,
                "following_users": 3,
                "followed_user_profiles": 3,
                "followed_user_repos": 7,
                "followed_users_done": 3,
                "activity_events": 5,
            },
        )
        self.assertNotIn("test-token", raw_path.read_text(encoding="utf-8"))

    def test_raw_completed_resume_is_zero_request_and_preserves_data(self) -> None:
        result, md_path = self.run_cli("--raw")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        requests_before = len(self.mock.state.requests)
        before = self.read_raw(md_path)

        result2, _ = self.run_cli("--raw", "--resume")
        self.assertEqual(result2.returncode, 0, msg=result2.stderr + result2.stdout)
        self.assertIn("Checkpoint already complete", result2.stderr)
        self.assertEqual(len(self.mock.state.requests), requests_before)
        after = self.read_raw(md_path)
        self.assertEqual(after["completed_at"], before["completed_at"])
        self.assertEqual(after["profile"], before["profile"])
        self.assertEqual(after["starred"], before["starred"])
        self.assertEqual(after["followed_users"], before["followed_users"])
        self.assertEqual(after["activity"], before["activity"])
        self.assertEqual(after["counts"], before["counts"])
        self.assertEqual(after["api"], before["api"])

    def test_raw_sidecar_survives_rate_limit_and_resumes(self) -> None:
        self.mock.state.rate_limit_on = ("profile", "bob")
        result, md_path = self.run_cli("--raw")
        self.assertEqual(result.returncode, 2, msg=result.stderr + result.stdout)
        self.assertIn("rate limit", result.stderr)
        raw_path = self.raw_path(md_path)
        self.assertTrue(raw_path.exists())
        partial = self.read_raw(md_path)
        self.assertIsNone(partial["completed_at"])
        self.assertEqual(partial["profile"]["login"], "alice")
        self.assertEqual(len(partial["starred"]), 4)
        self.assertEqual(len(partial["activity"]), 5)
        self.assertIn("bob", partial["followed_users"])
        self.assertFalse(partial["followed_users"]["bob"]["done"])
        self.assertEqual(partial["counts"]["following_users"], 3)
        self.assertLess(partial["counts"]["followed_users_done"], 3)
        self.assertIsNone(self.read_json(md_path)["completed_at"])

        self.mock.state.rate_limit_on = None
        result2, _ = self.run_cli("--raw", "--resume")
        self.assertEqual(result2.returncode, 0, msg=result2.stderr + result2.stdout)
        completed = self.read_raw(md_path)
        self.assertIsNotNone(completed["completed_at"])
        self.assertEqual(completed["counts"]["followed_users_done"], 3)
        self.assertEqual(completed["counts"]["followed_user_profiles"], 3)
        self.assertEqual(completed["counts"]["followed_user_repos"], 7)
        self.assertEqual(completed["counts"]["activity_events"], 5)
        self.assertTrue(all(entry["done"] for entry in completed["followed_users"].values()))

        # Completed top-level steps were not requested again.
        self.assertEqual(self.count_requests("/users/alice"), 1)
        self.assertEqual(self.count_requests("/users/alice/repos"), 3)
        self.assertEqual(self.count_requests("/users/alice/starred"), 2)
        self.assertEqual(self.count_requests("/users/alice/following"), 2)
        self.assertEqual(self.count_requests("/users/alice/events/public"), 3)
        self.assertEqual(self.count_requests("/users/bob"), 2)  # one rate-limited attempt + one success

    def test_raw_resume_requires_existing_raw_sidecar(self) -> None:
        result, md_path = self.run_cli()  # complete checkpoint without --raw
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        self.assertFalse(self.raw_path(md_path).exists())
        requests_before = len(self.mock.state.requests)

        result2, _ = self.run_cli("--raw", "--resume")
        self.assertEqual(result2.returncode, 1)
        self.assertIn("raw sidecar", result2.stderr)
        self.assertIn("--refresh --raw", result2.stderr)
        self.assertEqual(len(self.mock.state.requests), requests_before)
        self.assertFalse(self.raw_path(md_path).exists())

    def test_raw_resume_rejects_uncovered_checkpoint_data(self) -> None:
        result, md_path = self.run_cli("--raw")
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        raw_path = self.raw_path(md_path)
        raw = self.read_raw(md_path)
        raw["profile"] = None
        raw_path.write_text(json.dumps(raw), encoding="utf-8")
        requests_before = len(self.mock.state.requests)

        result2, _ = self.run_cli("--raw", "--resume")
        self.assertEqual(result2.returncode, 1)
        self.assertIn("does not cover", result2.stderr)
        self.assertIn("profile", result2.stderr)
        self.assertIn("--refresh --raw", result2.stderr)
        self.assertEqual(len(self.mock.state.requests), requests_before)

    def test_raw_export_records_disabled_sections_and_warnings(self) -> None:
        result, md_path = self.run_cli(
            "--raw",
            "--no-following-profiles",
            "--following-repos",
            "0",
            "--events",
            "0",
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr + result.stdout)
        raw = self.read_raw(md_path)
        data = self.read_json(md_path)
        self.assertIsNone(raw["activity"])
        self.assertIsNone(data["activity"])
        self.assertEqual(len(raw["following"]), 3)
        self.assertEqual(raw["counts"]["following_users"], 3)
        self.assertEqual(raw["counts"]["followed_users_done"], 3)
        self.assertEqual(raw["counts"]["followed_user_profiles"], 0)
        self.assertEqual(raw["counts"]["followed_user_repos"], 0)
        self.assertEqual(raw["counts"]["activity_events"], 0)
        for entry in raw["followed_users"].values():
            self.assertTrue(entry["done"])
            self.assertIsNone(entry["profile"])
            self.assertIsNone(entry["repos"])
        warnings = "\n".join(raw["warnings"])
        self.assertIn("--no-following-profiles", warnings)
        self.assertIn("--following-repos 0", warnings)
        self.assertIn("--events 0", warnings)


class UtilityTests(unittest.TestCase):
    def test_normalize_username(self) -> None:
        self.assertEqual(gh_user_dossier.normalize_username("demo-user"), "demo-user")
        self.assertEqual(gh_user_dossier.normalize_username("@demo-user"), "demo-user")
        self.assertEqual(
            gh_user_dossier.normalize_username("https://github.com/demo-user/repo"),
            "demo-user",
        )
        self.assertEqual(
            gh_user_dossier.normalize_username("https://github.com/demo-user/"),
            "demo-user",
        )
        for bad in ("", "-bad", "bad-", "bad space", "a/b", "bad_underscore"):
            with self.assertRaises(gh_user_dossier.UsageError):
                gh_user_dossier.normalize_username(bad)

    def test_escape_and_clip(self) -> None:
        self.assertEqual(gh_user_dossier.escape_md("a | b * c _ d ` e [f] <g>"), "a \\| b \\* c \\_ d \\` e \\[f\\] &lt;g&gt;")
        self.assertEqual(gh_user_dossier.escape_md("a & b"), "a &amp; b")
        self.assertEqual(gh_user_dossier.clip_text("x" * 10, 5), "xxxx…")
        self.assertEqual(gh_user_dossier.clip_text("line1\nline2", 0), "line1 line2")
        self.assertEqual(gh_user_dossier.clip_text(None, 10), "No description")
        self.assertEqual(gh_user_dossier.clip_text("   ", 10), "No description")
        self.assertEqual(gh_user_dossier.clip_text(None, 10, "（无简介）"), "（无简介）")

    def test_top_counts_and_age(self) -> None:
        from collections import Counter

        self.assertEqual(
            gh_user_dossier.top_counts(Counter({"Python": 3, "Go": 1}), 1),
            [{"name": "Python", "count": 3}],
        )
        self.assertEqual(
            gh_user_dossier.account_age_days("2020-01-01T00:00:00Z", "2021-01-01T00:00:00Z"),
            366,
        )
        self.assertEqual(
            gh_user_dossier.format_age("2025-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
            "~1 year",
        )
        self.assertEqual(
            gh_user_dossier.format_age("2025-01-01T00:00:00Z", "2026-01-01T00:00:00Z", "zh"),
            "约 1 年",
        )
        self.assertEqual(
            gh_user_dossier.format_age("2025-01-01T00:00:00Z", "2026-01-01T00:00:00Z", "both"),
            "~1 year / 约 1 年",
        )

    def test_argparse_rejects_invalid_following_repos(self) -> None:
        result = subprocess.run(
            [sys.executable, str(CLI), "demo-user", "--following-repos", "101", "--no-gh-cli"],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("between 0 and 100", result.stderr)

    def test_argparse_rejects_invalid_events(self) -> None:
        result = subprocess.run(
            [sys.executable, str(CLI), "demo-user", "--events", "301", "--no-gh-cli"],
            cwd=str(ROOT),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("between 0 and 300", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
