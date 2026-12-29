#!/usr/bin/env python3
"""Generate the fictional demonstration files in this directory.

Every account, repository, event, URL, and date below is invented. No GitHub
API call or other network access is made. The generated files are marked with
``synthetic_example: true`` and carry a visible "fictional demonstration data"
banner, so they cannot be mistaken for a real person's dossier.

Usage:
    python3 examples/build_demo.py           # write/refresh the demo files
    python3 examples/build_demo.py --check   # verify the files are up to date
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

import gh_user_dossier as dossier  # noqa: E402

DEMO_LOGIN = "demo-user"
DEMO_URL = f"https://github.example/{DEMO_LOGIN}"
GENERATED_AT = "2026-12-29T23:45:00Z"
COMPLETED_AT = "2026-12-30T00:00:00Z"
BASELINE_GENERATED_AT = "2026-12-01T07:45:00Z"
BASELINE_COMPLETED_AT = "2026-12-01T08:05:00Z"
BASE_OPTIONS: Dict[str, Any] = {
    "following_repos": 3,
    "repo_sort": "pushed",
    "include_forks": False,
    "fetch_following_profiles": True,
    "desc_chars": 180,
    "events": 30,
}
VARIANTS = (
    ("en", "demo-user"),
    ("zh", "demo-user.zh-CN"),
    ("both", "demo-user.bilingual"),
)


def synthetic_id(kind: str, key: str) -> int:
    """Deterministic fake numeric id (crc32, never derived from a real account)."""
    offsets = {"profile": 800_000_000, "repo": 700_000_000}
    return offsets.get(kind, 900_000_000) + (zlib.crc32(f"{kind}:{key}".encode("utf-8")) % 90_000_000)


def make_profile(
    login: str,
    *,
    name: str,
    bio: Optional[str],
    company: Optional[str] = None,
    location: Optional[str] = None,
    blog: str = "",
    email: Optional[str] = None,
    twitter: Optional[str] = None,
    public_repos: int,
    followers: int,
    following: int,
    created_at: str,
    updated_at: str,
    public_gists: int = 0,
) -> Dict[str, Any]:
    return {
        "login": login,
        "id": synthetic_id("profile", login),
        "name": name,
        "bio": bio,
        "company": company,
        "location": location,
        "blog": blog,
        "email": email,
        "twitter_username": twitter,
        "hireable": None,
        "public_repos": public_repos,
        "public_gists": public_gists,
        "followers": followers,
        "following": following,
        "created_at": created_at,
        "updated_at": updated_at,
        "avatar_url": f"https://example.com/avatars/{login}.png",
        "html_url": f"https://github.example/{login}",
        "type": "User",
    }


def make_repo(
    owner: str,
    name: str,
    *,
    description: Optional[str],
    language: Optional[str],
    topics: List[str],
    stars: int,
    forks: int,
    pushed_at: str,
    created_at: str = "2025-01-01T00:00:00Z",
    archived: bool = False,
    fork: bool = False,
) -> Dict[str, Any]:
    full_name = f"{owner}/{name}"
    return {
        "id": synthetic_id("repo", full_name),
        "name": name,
        "full_name": full_name,
        "html_url": f"https://github.example/{full_name}",
        "description": description,
        "homepage": "",
        "language": language,
        "topics": list(topics),
        "stargazers_count": stars,
        "forks_count": forks,
        "open_issues_count": 0,
        "size": 240,
        "archived": archived,
        "disabled": False,
        "fork": fork,
        "is_template": False,
        "visibility": "public",
        "default_branch": "main",
        "license": {
            "key": "mit",
            "name": "MIT License",
            "spdx_id": "MIT",
            "url": "https://example.com/licenses/mit",
        },
        "created_at": created_at,
        "updated_at": pushed_at,
        "pushed_at": pushed_at,
    }


def make_following(
    login: str,
    *,
    profile: Dict[str, Any],
    repos: List[Dict[str, Any]],
    processed_at: str,
) -> Dict[str, Any]:
    return {
        "login": login,
        "html_url": profile["html_url"],
        "profile": profile,
        "profile_error": None,
        "repos": repos,
        "repos_error": None,
        "done": True,
        "processed_at": processed_at,
    }


def make_event(
    etype: str,
    created_at: str,
    repo: str,
    meta: Dict[str, Any],
) -> Dict[str, Any]:
    return {
        "type": etype,
        "created_at": created_at,
        "repo": repo,
        "repo_url": f"https://github.example/{repo}",
        "meta": dict(meta),
    }


def build_current() -> Dict[str, Any]:
    """Return the synthetic *current* snapshot (before per-language options)."""
    profile = make_profile(
        DEMO_LOGIN,
        name="Demo User",
        bio=(
            "Fictional demo account for github-user-dossier. "
            "Example data only — not a real person."
        ),
        company="Example Works",
        location="Example City",
        blog="https://example.com/demo-user",
        email="demo-user@example.com",
        twitter="demo_user",
        public_repos=5,
        public_gists=1,
        followers=42,
        following=3,
        created_at="2023-03-15T09:00:00Z",
        updated_at="2026-12-29T23:30:00Z",
    )

    ledger_lite = make_repo(
        "demo-user",
        "ledger-lite",
        description="A tiny double-entry ledger example for learning bookkeeping.",
        language="Python",
        topics=["accounting", "demo", "python"],
        stars=18,
        forks=4,
        created_at="2025-01-10T10:00:00Z",
        pushed_at="2026-12-20T14:30:00Z",
    )
    lantern_notes = make_repo(
        "demo-user",
        "lantern-notes",
        description="A fictional note-taking CLI used to demonstrate Markdown output.",
        language="Rust",
        topics=["cli", "notes", "demo"],
        stars=12,
        forks=2,
        created_at="2025-04-02T08:00:00Z",
        pushed_at="2026-11-28T09:10:00Z",
    )
    plot_twist = make_repo(
        "demo-user",
        "plot-twist",
        description="Synthetic chart helper for the demo dataset.",
        language="TypeScript",
        topics=["charts", "demo", "typescript"],
        stars=7,
        forks=1,
        created_at="2026-02-14T11:00:00Z",
        pushed_at="2026-10-05T16:45:00Z",
    )
    old_sketch = make_repo(
        "demo-user",
        "old-sketch",
        description="An archived prototype kept for historical context.",
        language="HTML",
        topics=["archive", "prototype"],
        stars=2,
        forks=0,
        created_at="2024-06-01T12:00:00Z",
        pushed_at="2025-05-11T07:20:00Z",
        archived=True,
    )
    sample_forks = make_repo(
        "demo-user",
        "sample-forks",
        description="A fictional fork repository used to show fork filtering.",
        language="Shell",
        topics=["demo"],
        stars=0,
        forks=0,
        created_at="2026-03-01T09:00:00Z",
        pushed_at="2026-09-01T10:00:00Z",
        fork=True,
    )
    own_repos = [ledger_lite, lantern_notes, plot_twist, old_sketch, sample_forks]

    mini_ledger = make_repo(
        "example-labs",
        "mini-ledger",
        description="Reference implementation used in fictional ledger tutorials.",
        language="Python",
        topics=["accounting", "examples", "python"],
        stars=120,
        forks=14,
        created_at="2024-02-10T00:00:00Z",
        pushed_at="2026-11-20T00:00:00Z",
    )
    quiet_cli = make_repo(
        "sample-collective",
        "quiet-cli",
        description="A fake CLI toolkit for demonstrating starred-project output.",
        language="TypeScript",
        topics=["cli", "demo", "typescript"],
        stars=64,
        forks=6,
        created_at="2025-01-15T00:00:00Z",
        pushed_at="2026-09-30T00:00:00Z",
    )
    field_notes = make_repo(
        "demo-foundation",
        "field-notes",
        description="Example research notes used to illustrate topics.",
        language="Python",
        topics=["notes", "research", "examples"],
        stars=33,
        forks=3,
        created_at="2024-09-20T00:00:00Z",
        pushed_at="2026-08-12T00:00:00Z",
    )
    starred = [
        {"starred_at": "2026-12-01T08:30:00Z", "repo": mini_ledger},
        {"starred_at": "2026-10-18T12:00:00Z", "repo": quiet_cli},
        {"starred_at": "2026-09-05T09:15:00Z", "repo": field_notes},
    ]

    casey_profile = make_profile(
        "casey-demo",
        name="Casey Demo",
        bio="Fictional collaborator account for the synthetic dossier example.",
        company="Example Works",
        location="Sample Town",
        blog="https://example.com/casey",
        twitter="casey_demo",
        public_repos=3,
        followers=128,
        following=9,
        created_at="2024-02-10T09:00:00Z",
        updated_at="2026-12-18T10:00:00Z",
    )
    jordan_profile = make_profile(
        "jordan-sample",
        name="Jordan Sample",
        bio="Fictional maintainer of example repositories.",
        company="Sample Studio",
        location="Demo City",
        public_repos=3,
        followers=305,
        following=12,
        created_at="2022-07-04T09:00:00Z",
        updated_at="2026-12-15T10:00:00Z",
    )
    morgan_profile = make_profile(
        "morgan-example",
        name="Morgan Example",
        bio=None,
        company="Sample Studio",
        location=None,
        public_repos=3,
        followers=77,
        following=4,
        created_at="2025-05-20T09:00:00Z",
        updated_at="2026-12-09T10:00:00Z",
    )

    casey_repos = [
        make_repo(
            "casey-demo", "event-tape",
            description="A toy event log used to demo activity sections.",
            language="TypeScript", topics=["demo", "events"], stars=9, forks=1,
            created_at="2025-06-01T00:00:00Z", pushed_at="2026-12-18T11:00:00Z",
        ),
        make_repo(
            "casey-demo", "field-notes",
            description="Synthetic field notes with examples only.",
            language="HTML", topics=["notes", "demo"], stars=4, forks=0,
            created_at="2025-08-01T00:00:00Z", pushed_at="2026-12-02T12:00:00Z",
        ),
        make_repo(
            "casey-demo", "scratch-pad",
            description=None,
            language=None, topics=[], stars=1, forks=0,
            created_at="2025-09-01T00:00:00Z", pushed_at="2026-11-11T13:00:00Z",
        ),
    ]
    jordan_repos = [
        make_repo(
            "jordan-sample", "puzzle-kit",
            description="A made-up puzzle toolkit for the demo.",
            language="Python", topics=["demo", "puzzles", "python"], stars=21, forks=3,
            created_at="2024-04-01T00:00:00Z", pushed_at="2026-12-15T14:00:00Z",
        ),
        make_repo(
            "jordan-sample", "tiny-parser",
            description="Example parser with a synthetic test fixture.",
            language="Go", topics=["demo", "parser"], stars=11, forks=2,
            created_at="2024-10-01T00:00:00Z", pushed_at="2026-11-20T15:00:00Z",
        ),
        make_repo(
            "jordan-sample", "docs-theme",
            description="Fictional docs theme used for layout examples.",
            language="CSS", topics=["docs", "theme"], stars=3, forks=0,
            created_at="2025-02-01T00:00:00Z", pushed_at="2026-10-01T16:00:00Z",
        ),
    ]
    morgan_repos = [
        make_repo(
            "morgan-example", "pixel-ledger",
            description="Synthetic canvas ledger demo.",
            language="JavaScript", topics=["canvas", "demo"], stars=6, forks=1,
            created_at="2025-06-15T00:00:00Z", pushed_at="2026-12-09T17:00:00Z",
        ),
        make_repo(
            "morgan-example", "link-check",
            description="A pretend link checker for sample content.",
            language="Python", topics=["demo", "links"], stars=2, forks=0,
            created_at="2025-07-15T00:00:00Z", pushed_at="2026-09-27T18:00:00Z",
        ),
        make_repo(
            "morgan-example", "site",
            description=None,
            language=None, topics=[], stars=0, forks=0,
            created_at="2025-08-15T00:00:00Z", pushed_at="2026-08-16T19:00:00Z",
        ),
    ]
    following = [
        make_following(
            "casey-demo", profile=casey_profile, repos=casey_repos,
            processed_at="2026-12-29T23:42:00Z",
        ),
        make_following(
            "jordan-sample", profile=jordan_profile, repos=jordan_repos,
            processed_at="2026-12-29T23:43:00Z",
        ),
        make_following(
            "morgan-example", profile=morgan_profile, repos=morgan_repos,
            processed_at="2026-12-29T23:44:00Z",
        ),
    ]

    activity = [
        make_event("PushEvent", "2026-12-29T09:30:00Z", "demo-user/ledger-lite",
                   {"commits": 3, "ref": "main"}),
        make_event("ReleaseEvent", "2026-12-27T15:20:00Z", "demo-user/lantern-notes",
                   {"action": "published", "tag": "v0.4.0"}),
        make_event("PullRequestEvent", "2026-12-24T11:05:00Z", "example-labs/mini-ledger",
                   {"action": "closed", "merged": True, "number": 42,
                    "title": "Add sample CSV export"}),
        make_event("IssuesEvent", "2026-12-21T08:15:00Z", "example-labs/mini-ledger",
                   {"action": "opened", "number": 17, "title": "Clarify example setup"}),
        make_event("WatchEvent", "2026-12-18T19:40:00Z", "sample-collective/quiet-cli", {}),
        make_event("CreateEvent", "2026-12-15T10:00:00Z", "demo-user/plot-twist",
                   {"ref_type": "tag", "ref": "v0.1.0"}),
    ]

    return {
        "schema": dossier.SCHEMA,
        "version": dossier.__version__,
        "generated_at": GENERATED_AT,
        "updated_at": COMPLETED_AT,
        "completed_at": COMPLETED_AT,
        "synthetic_example": True,
        "target": {"login": DEMO_LOGIN, "url": DEMO_URL},
        "options": None,  # filled per language variant
        "profile": profile,
        "own_repos": own_repos,
        "starred": starred,
        "following": following,
        "activity": activity,
        "activity_error": None,
        "activity_fetched_at": COMPLETED_AT,
        "api": {
            "requests": 0,
            "authenticated": False,
            "rate_limit": {"limit": None, "remaining": None, "reset": None, "reset_at": None},
        },
        "summary": None,
    }


def build_baseline(current: Dict[str, Any]) -> Dict[str, Any]:
    """Return a synthetic earlier snapshot used to demonstrate --compare."""
    baseline = copy.deepcopy(current)
    baseline.pop("changes", None)
    baseline["generated_at"] = BASELINE_GENERATED_AT
    baseline["updated_at"] = BASELINE_COMPLETED_AT
    baseline["completed_at"] = BASELINE_COMPLETED_AT
    baseline["synthetic_example"] = True

    profile = baseline["profile"]
    profile["bio"] = "Fictional demo account for synthetic examples."
    profile["followers"] = 39
    profile["following"] = 2
    profile["public_repos"] = 4
    profile["updated_at"] = "2026-12-01T07:40:00Z"

    old_ledger = copy.deepcopy(next(r for r in current["own_repos"] if r["name"] == "ledger-lite"))
    old_ledger["description"] = "A tiny double-entry ledger example."
    old_ledger["stargazers_count"] = 14
    old_ledger["forks_count"] = 3
    old_ledger["pushed_at"] = "2026-11-30T16:00:00Z"
    old_ledger["updated_at"] = "2026-11-30T16:00:00Z"

    keep_own = {"lantern-notes", "old-sketch", "sample-forks"}
    baseline["own_repos"] = [old_ledger] + [
        copy.deepcopy(r) for r in current["own_repos"] if r["name"] in keep_own
    ]
    baseline["starred"] = [
        copy.deepcopy(item)
        for item in current["starred"]
        if item["repo"]["name"] in {"quiet-cli", "field-notes"}
    ]
    baseline["following"] = [
        copy.deepcopy(entry)
        for entry in current["following"]
        if entry["login"] != "morgan-example"
    ]
    # Events are not diffed; keep a small, harmless synthetic list for completeness.
    baseline["activity"] = copy.deepcopy(current["activity"])
    return baseline


def build_variant(lang: str) -> Dict[str, Any]:
    data = build_current()
    baseline = build_baseline(data)
    options = dict(BASE_OPTIONS)
    options["lang"] = lang
    data["options"] = options
    data["changes"] = dossier.compute_changes(baseline, data)
    data["summary"] = dossier.compute_summary(data, options)
    return data


def render_variant(lang: str, main_name: str) -> Dict[str, str]:
    data = build_variant(lang)
    options = data["options"]
    markdown = dossier.render_markdown(data, options)
    brief = dossier.render_brief(data, options, main_name=main_name)
    # render_markdown keeps data["summary"] in sync with the embedded JSON.
    data["summary"] = dossier.compute_summary(data, options)
    json_text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    return {"markdown": markdown, "json": json_text, "brief": brief}


def expected_files() -> Dict[str, str]:
    files: Dict[str, str] = {}
    for lang, base in VARIANTS:
        rendered = render_variant(lang, f"{base}.md")
        files[f"{base}.md"] = rendered["markdown"]
        files[f"{base}.json"] = rendered["json"]
        files[f"{base}.brief.md"] = rendered["brief"]
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate fictional demo example files.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify existing demo files match generated output without writing",
    )
    args = parser.parse_args()
    files = expected_files()
    if args.check:
        mismatches = []
        for name, content in sorted(files.items()):
            path = EXAMPLES_DIR / name
            if not path.exists():
                mismatches.append(f"missing: {name}")
            elif path.read_text(encoding="utf-8") != content:
                mismatches.append(f"out of date: {name}")
        for name in sorted(p.name for p in EXAMPLES_DIR.glob("demo*")):
            if name not in files:
                mismatches.append(f"unexpected demo file: {name}")
        if mismatches:
            for item in mismatches:
                print(item, file=sys.stderr)
            print("Demo examples are out of date; run: python3 examples/build_demo.py", file=sys.stderr)
            return 1
        print(f"Demo examples are up to date ({len(files)} files).")
        return 0
    for name, content in sorted(files.items()):
        path = EXAMPLES_DIR / name
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(content, encoding="utf-8")
        tmp.replace(path)
        print(f"wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
