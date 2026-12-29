#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
github-user-dossier — collect a GitHub user's public footprint into an
AI-friendly dossier (Markdown + JSON).

Collected (public GitHub REST API data only):
  - Public profile (name, bio, company, location, links, account age, ...)
  - Own public repositories (description, language, stars, forks, topics, dates, ...)
  - All starred repositories (including starred_at)
  - All followed users (name, bio, followers, ...) and each user's latest N
    public repositories (default 3, customizable)

Outputs:
  - Markdown dossier for AI / human analysis (summary JSON + analysis prompts)
  - Sibling JSON file with the full structured data (also the checkpoint file)

English is the standard language (default). Chinese is available as an
auxiliary language via ``--lang zh`` (Chinese output) or ``--lang both``
(English-first bilingual Markdown). Console messages follow ``--lang zh``;
in ``both`` mode the console stays English.

Uses only the Python standard library and public GitHub REST API endpoints.
Never requests private repositories or private data.

Usage:
    python3 gh_user_dossier.py <username>
    python3 gh_user_dossier.py <username> --following-repos 5
    python3 gh_user_dossier.py <username> --lang both
    python3 gh_user_dossier.py <username> --resume

Auth: GITHUB_TOKEN / GH_TOKEN → `gh auth token` → anonymous (60 requests/hour).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
from urllib import error, parse, request

__version__ = "2.2.0"
SCHEMA = "github-user-dossier/v1"
RAW_SCHEMA = "github-user-dossier-raw/v1"
DEFAULT_API_BASE = "https://api.github.com"
USER_AGENT = f"github-user-dossier/{__version__}"
DEFAULT_FOLLOWING_REPOS = 3
DEFAULT_DESC_CHARS = 180
DEFAULT_EVENTS = 30
MAX_EVENTS = 300
MAX_COMPARE_ITEMS = 30
DEFAULT_LANG = "en"
LANG_CHOICES = ("en", "zh", "both")
# The standalone editions in the repository root are generated from this source
# with FIXED_LANG set to "en", "zh", or "both". They lock the output/console
# language and omit the --lang option. The source itself leaves it as None so
# tests and maintainers can exercise every language mode from one file.
FIXED_LANG: Optional[str] = None
EXIT_OK = 0
EXIT_ERROR = 1
EXIT_INCOMPLETE = 2

SORT_FIELDS = {
    "pushed": "pushed_at",
    "created": "created_at",
    "updated": "updated_at",
}
SORT_LABELS = {
    "en": {
        "pushed": "last push",
        "created": "creation date",
        "updated": "last update",
    },
    "zh": {
        "pushed": "最近推送",
        "created": "创建时间",
        "updated": "最近更新",
    },
}
FETCH_OPTION_KEYS = (
    "following_repos",
    "repo_sort",
    "include_forks",
    "fetch_following_profiles",
    "events",
)
USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")


# ---------------------------------------------------------------------------
# Console / error messages (English is the standard; Chinese is auxiliary)
# ---------------------------------------------------------------------------

MESSAGES: Dict[str, Dict[str, str]] = {
    "en": {
        "unknown_error": "unknown error",
        "invalid_username": (
            "Invalid GitHub username. Pass a username, @username, or profile URL, e.g. demo-user"
        ),
        "cross_origin": (
            "GitHub API pagination link points to another site; refusing to send credentials."
        ),
        "network_failed": "Network request failed: {reason}",
        "empty_or_non_json": "GitHub API returned empty or non-JSON content (HTTP {status}).",
        "auth_failed": (
            "GitHub authentication failed (HTTP 401). Check whether GITHUB_TOKEN / GH_TOKEN "
            "is valid, or run `gh auth login` again; the token may also be expired."
        ),
        "rate_limit": (
            "GitHub API rate limit reached; collection paused. {reset_text}. "
            "Checkpoint saved; continue later with --resume. "
            "An authenticated token (5,000 requests/hour) is recommended."
        ),
        "rate_limit_reset_known": "Estimated reset time: {reset_at}",
        "rate_limit_reset_unknown": "reset time unknown",
        "not_found": "GitHub resource not found or not visible (HTTP 404): {message}",
        "http_failed": "GitHub API request failed (HTTP {status}): {message}",
        "retry_exhausted": "GitHub API request failed: maximum retry attempts exceeded.",
        "non_list": "GitHub API returned a non-list payload; cannot paginate.",
        "profile_format": "Unexpected profile payload format.",
        "checkpoint_read_error": (
            "Cannot read checkpoint file {path}: {error}. "
            "Use --refresh to re-collect, or choose a new --output."
        ),
        "checkpoint_schema": (
            "Incompatible checkpoint format. Use --refresh to re-collect, or choose a new --output."
        ),
        "checkpoint_wrong_user": (
            "Checkpoint belongs to a different user ({found!r}), not the requested target "
            "{login!r}. Choose a different --output or use --refresh."
        ),
        "checkpoint_option_item": "{key}: checkpoint={old!r} / current={new!r}",
        "checkpoint_options": (
            "Checkpoint collection options differ from this run: {details}. "
            "Use --refresh to re-collect, or choose a new --output."
        ),
        "resume_refresh_conflict": "--resume and --refresh cannot be used together.",
        "output_must_md": (
            "--output must end with .md (the matching .json is generated automatically)."
        ),
        "resume_missing": "Note: no checkpoint found at {path}; starting from scratch.",
        "refresh_ignored": "Ignoring existing data; re-collecting: {path}",
        "anonymous_hint": (
            "Note: no GitHub token detected; using anonymous quota (60 requests/hour). "
            "Rate limits are likely with many followed users; set GITHUB_TOKEN or run `gh auth login`."
        ),
        "token_used": "Using GitHub token (source: {source})",
        "already_complete": (
            "Checkpoint already complete: no GitHub API requests; re-rendering the document only."
        ),
        "fetching_profile": "Fetching profile: {login}",
        "using_profile": "Using checkpoint: profile already collected ({login})",
        "fetching_own_repos": "Fetching own public repositories…",
        "fetched_own_repos": "Fetched {count} public repositories",
        "using_own_repos": "Using checkpoint: {count} public repositories already collected",
        "fetching_starred": "Fetching starred repositories…",
        "fetched_starred": "Fetched {count} starred repositories",
        "using_starred": "Using checkpoint: {count} starred repositories already collected",
        "fetching_following": "Fetching following list…",
        "following_count": "{count} followed users",
        "using_following": "Using checkpoint: {count} followed users already collected",
        "resume_progress": "Resuming: {done}/{total} followed users already done",
        "item_projects": "{count} projects",
        "item_profile_failed": "profile fetch failed",
        "item_repos_failed": "project fetch failed",
        "progress_log": "[{index}/{total}] {display} (@{login}): {status}",
        "paused": "Paused: {error}",
        "checkpoint_saved": "Checkpoint saved: {path}",
        "resume_hint": (
            "Continue later: python3 gh_user_dossier.py {login} -o {md_path} --resume"
        ),
        "error": "Error: {error}",
        "checkpoint_maybe_saved": "Checkpoint (if any) saved: {path}",
        "interrupted_saved": "Interrupted; current progress saved.",
        "resume_hint_interrupt": (
            "Resume: python3 gh_user_dossier.py {login} -o {md_path} --resume"
        ),
        "saved_checkpoint_retry": "Saved checkpoint: {path} (retry with --resume)",
        "write_failed": "Error: failed to write output: {error}",
        "markdown_generated": "Markdown written: {path}",
        "json_generated": "JSON written: {path}",
        "complete_summary": (
            "Done: @{login} · own public projects {own} (forks ignored: {forks}) · "
            "starred {starred} · following {following} · API requests {requests}"
        ),
        "follow_failures_note": (
            "Note: profile fetch failures: {profiles}; project fetch failures: {repos}; "
            "see the markers in the document."
        ),
        "fetching_activity": "Fetching recent public activity (up to {limit} events)…",
        "fetched_activity": "Fetched {count} recent public events",
        "using_activity": "Using checkpoint: {count} recent public events already collected",
        "activity_failed": "Warning: recent public activity was not collected: {error}",
        "brief_written": "Brief written: {path}",
        "raw_written": "Raw data written: {path}",
        "raw_missing_on_resume": (
            "Cannot resume with --raw: raw sidecar {path} not found. Raw data cannot be "
            "reconstructed from the trimmed checkpoint; run again with --refresh --raw "
            "(or use a fresh --output)."
        ),
        "raw_read_error": (
            "Cannot read raw sidecar {path}: {error}. Use --refresh --raw to rebuild it, "
            "or choose a new --output."
        ),
        "raw_schema": (
            "Incompatible raw sidecar format (expected schema {schema}). "
            "Use --refresh --raw to rebuild it, or choose a new --output."
        ),
        "raw_wrong_user": (
            "Raw sidecar belongs to a different user ({found!r}), not the requested target "
            "{login!r}. Use --refresh --raw or choose a new --output."
        ),
        "raw_options": (
            "Raw sidecar collection options differ from this run: {details}. "
            "Use --refresh --raw to rebuild it."
        ),
        "raw_incomplete": (
            "The checkpoint contains data that the raw sidecar {path} does not cover ({detail}). "
            "Use --refresh --raw to rebuild it."
        ),
        "compare_read_error": "Cannot read comparison snapshot {path}: {error}.",
        "compare_schema": "Comparison snapshot has an incompatible schema (expected {schema}).",
        "compare_wrong_user": (
            "Comparison snapshot belongs to a different user ({found!r}), "
            "not the requested target {login!r}."
        ),
        "compare_incomplete": (
            "Comparison snapshot is incomplete (no completed_at). "
            "Use a completed dossier as --compare input."
        ),
        "cancelled": "Cancelled.",
    },
    "zh": {
        "unknown_error": "未知错误",
        "invalid_username": (
            "GitHub 用户名格式无效。请传入用户名、@用户名 或个人主页 URL，例如：demo-user"
        ),
        "cross_origin": "GitHub API 返回的分页链接指向了其他站点，已拒绝携带凭据访问。",
        "network_failed": "网络请求失败：{reason}",
        "empty_or_non_json": "GitHub API 返回了空内容或非 JSON 内容（HTTP {status}）。",
        "auth_failed": (
            "GitHub 认证失败（HTTP 401）。请检查 GITHUB_TOKEN / GH_TOKEN 是否有效，"
            "或重新执行 `gh auth login`；也可检查 token 是否过期。"
        ),
        "rate_limit": (
            "GitHub API 速率限制已触发，采集已暂停。{reset_text}。断点已保存；"
            "稍后使用 --resume 继续，建议使用带认证的 token（默认 5,000 次/小时）。"
        ),
        "rate_limit_reset_known": "预计重置时间：{reset_at}",
        "rate_limit_reset_unknown": "重置时间未知",
        "not_found": "GitHub 资源不存在或不可见（HTTP 404）：{message}",
        "http_failed": "GitHub API 请求失败（HTTP {status}）：{message}",
        "retry_exhausted": "GitHub API 请求失败：超过最大重试次数。",
        "non_list": "GitHub API 返回了非列表数据，无法继续分页。",
        "profile_format": "用户资料返回格式异常。",
        "checkpoint_read_error": (
            "无法读取断点文件 {path}：{error}。可加 --refresh 重新采集，或使用新的 --output。"
        ),
        "checkpoint_schema": "断点文件格式不兼容。可加 --refresh 重新采集，或使用新的 --output。",
        "checkpoint_wrong_user": (
            "断点文件属于另一个用户（{found!r}），与本次目标 {login!r} 不一致。"
            "请更换 --output 或加 --refresh。"
        ),
        "checkpoint_option_item": "{key}: 断点={old!r} / 本次={new!r}",
        "checkpoint_options": (
            "断点文件与本次的采集选项不一致：{details}。"
            "请加 --refresh 重新采集，或使用新的 --output。"
        ),
        "resume_refresh_conflict": "--resume 与 --refresh 不能同时使用。",
        "output_must_md": "--output 需要以 .md 结尾（对应的 .json 会自动生成）。",
        "resume_missing": "提示：未找到断点文件 {path}，将从头开始采集。",
        "refresh_ignored": "已忽略旧数据，重新采集：{path}",
        "anonymous_hint": (
            "提示：未检测到 GitHub Token，将使用匿名配额（60 次/小时）。"
            "关注用户较多时容易触发速率限制；建议设置 GITHUB_TOKEN 或执行 `gh auth login`。"
        ),
        "token_used": "使用 GitHub Token（来源：{source}）",
        "already_complete": "断点已完成：不再请求 GitHub API，直接重新生成文档。",
        "fetching_profile": "正在获取用户资料：{login}",
        "using_profile": "使用断点：已有用户资料（{login}）",
        "fetching_own_repos": "正在获取自己的公开项目…",
        "fetched_own_repos": "已获取 {count} 个公开项目",
        "using_own_repos": "使用断点：已有 {count} 个公开项目",
        "fetching_starred": "正在获取 Star 项目…",
        "fetched_starred": "已获取 {count} 个 Star 项目",
        "using_starred": "使用断点：已有 {count} 个 Star 项目",
        "fetching_following": "正在获取关注列表…",
        "following_count": "共关注 {count} 个用户",
        "using_following": "使用断点：关注列表共 {count} 个用户",
        "resume_progress": "断点续跑：已完成 {done}/{total} 个关注用户",
        "item_projects": "{count} 个项目",
        "item_profile_failed": "资料获取失败",
        "item_repos_failed": "项目获取失败",
        "progress_log": "[{index}/{total}] {display}（@{login}）：{status}",
        "paused": "已暂停：{error}",
        "checkpoint_saved": "断点已保存：{path}",
        "resume_hint": "稍后继续：python3 gh_user_dossier.py {login} -o {md_path} --resume",
        "error": "错误：{error}",
        "checkpoint_maybe_saved": "断点（如有）已保存：{path}",
        "interrupted_saved": "已中断，当前进度已保存。",
        "resume_hint_interrupt": "继续：python3 gh_user_dossier.py {login} -o {md_path} --resume",
        "saved_checkpoint_retry": "已保存的断点：{path}（可加 --resume 重试）",
        "write_failed": "错误：写入输出文件失败：{error}",
        "markdown_generated": "Markdown 已生成：{path}",
        "json_generated": "JSON 数据已生成：{path}",
        "complete_summary": (
            "采集完成：@{login} · 公开项目 {own} 个（忽略 Fork {forks} 个）"
            " · Star {starred} 个 · 关注 {following} 人 · API 请求 {requests} 次"
        ),
        "follow_failures_note": (
            "注意：关注用户中资料获取失败 {profiles} 个，项目获取失败 {repos} 个；详见文档对应标注。"
        ),
        "fetching_activity": "正在获取最近公开动态（最多 {limit} 条）…",
        "fetched_activity": "已获取 {count} 条最近公开动态",
        "using_activity": "使用断点：已有 {count} 条最近公开动态",
        "activity_failed": "警告：未能获取最近公开动态：{error}",
        "brief_written": "AI 简报已生成：{path}",
        "raw_written": "原始数据已生成：{path}",
        "raw_missing_on_resume": (
            "无法在 --resume 时使用 --raw：未找到原始数据旁路文件 {path}。"
            "已裁剪的断点无法还原原始数据；请使用 --refresh --raw 重新采集，或更换 --output。"
        ),
        "raw_read_error": (
            "无法读取原始数据旁路文件 {path}：{error}。请使用 --refresh --raw 重建，或更换 --output。"
        ),
        "raw_schema": (
            "原始数据旁路文件格式不兼容（期望 schema {schema}）。"
            "请使用 --refresh --raw 重建，或更换 --output。"
        ),
        "raw_wrong_user": (
            "原始数据旁路文件属于另一个用户（{found!r}），与本次目标 {login!r} 不一致。"
            "请使用 --refresh --raw 或更换 --output。"
        ),
        "raw_options": (
            "原始数据旁路文件的采集选项与本次不一致：{details}。请使用 --refresh --raw 重建。"
        ),
        "raw_incomplete": (
            "断点中包含原始数据旁路文件 {path} 未覆盖的数据（{detail}）。"
            "请使用 --refresh --raw 重建。"
        ),
        "compare_read_error": "无法读取对比快照 {path}：{error}。",
        "compare_schema": "对比快照的 schema 不兼容（期望 {schema}）。",
        "compare_wrong_user": "对比快照属于另一个用户（{found!r}），与本次目标 {login!r} 不一致。",
        "compare_incomplete": (
            "对比快照尚未完成（缺少 completed_at）。请使用已完成的档案作为 --compare 输入。"
        ),
        "cancelled": "已取消。",
    },
}


def ui_lang(lang: str) -> str:
    """Console/message language: ``zh`` only for ``--lang zh``; ``both`` keeps English."""
    return "zh" if lang == "zh" else "en"


def tr(lang: str, message_key: str, **kwargs: Any) -> str:
    """Translate one console/error message key. Falls back to English."""
    table = MESSAGES.get(ui_lang(lang), MESSAGES["en"])
    text = table.get(message_key, MESSAGES["en"].get(message_key, message_key))
    return text.format(**kwargs) if kwargs else text


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


class DossierError(Exception):
    """Base class for all expected errors."""


class UsageError(DossierError):
    """Invalid arguments, input, or output path."""


class GitHubError(DossierError):
    def __init__(
        self,
        message: str,
        *,
        status: Optional[int] = None,
        url: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.url = url


class AuthError(GitHubError):
    """GitHub authentication failure / unauthorized."""


class RateLimitError(GitHubError):
    """GitHub API rate limit; the checkpoint is saved for a later --resume."""

    def __init__(
        self,
        message: str,
        *,
        reset_at: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(message, **kwargs)
        self.reset_at = reset_at


# ---------------------------------------------------------------------------
# Time / text / path helpers
# ---------------------------------------------------------------------------


def utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def parse_iso(value: Optional[str]) -> Optional[datetime]:
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def format_date(value: Optional[str], fallback: str = "—") -> str:
    parsed = parse_iso(value)
    if not parsed:
        return fallback
    return parsed.strftime("%Y-%m-%d")


def account_age_days(created_at: Optional[str], reference: Optional[str]) -> Optional[int]:
    created = parse_iso(created_at)
    ref = parse_iso(reference)
    if not created or not ref:
        return None
    return max(0, (ref - created).days)


def normalize_username(value: str, lang: str = DEFAULT_LANG) -> str:
    raw = str(value or "").strip()
    if raw.startswith(("http://", "https://")):
        parsed = parse.urlparse(raw)
        segments = [segment for segment in parsed.path.split("/") if segment]
        raw = segments[0] if segments else ""
    raw = raw.lstrip("@").strip()
    if not raw or not USERNAME_RE.match(raw):
        raise UsageError(tr(lang, "invalid_username"))
    return raw


def normalize_whitespace(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def escape_md(value: Any) -> str:
    """Escape a dynamic string for Markdown inline text / table cells."""
    text = normalize_whitespace(value)
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for char in ("\\", "*", "_", "`", "[", "]", "|"):
        text = text.replace(char, "\\" + char)
    return text


def clip_text(value: Any, limit: int, fallback: str = "No description") -> str:
    """Clean, clip and escape a repository description. ``limit=0`` means unlimited."""
    text = normalize_whitespace(value)
    if not text:
        return fallback
    if limit and len(text) > limit:
        text = text[: max(1, limit - 1)].rstrip() + "…"
    return escape_md(text)


def format_topics(topics: Any, limit: int = 10) -> str:
    if not isinstance(topics, list):
        return "—"
    cleaned = []
    for topic in topics:
        text = normalize_whitespace(topic).replace("`", "")
        if text:
            cleaned.append(text)
    if not cleaned:
        return "—"
    shown = cleaned[:limit]
    result = ", ".join(f"`{escape_md(t)}`" for t in shown)
    if len(cleaned) > limit:
        result += " …"
    return result


def fmt_num(value: Any) -> str:
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return "—"


def format_age(
    created_at: Optional[str],
    reference: Optional[str],
    lang: str = DEFAULT_LANG,
) -> str:
    days = account_age_days(created_at, reference)
    if days is None:
        return "—"
    years = days // 365
    if years >= 1:
        en = f"~{years} year" if years == 1 else f"~{years} years"
        zh = f"约 {years} 年"
    else:
        en = f"{days} day" if days == 1 else f"{days} days"
        zh = f"{days} 天"
    if lang == "zh":
        return zh
    if lang == "both":
        return f"{en} / {zh}"
    return en


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def atomic_write_json(path: Path, data: Any) -> None:
    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def save_checkpoint(path: Path, data: Dict[str, Any]) -> None:
    data["updated_at"] = utc_now()
    atomic_write_json(path, data)


# ---------------------------------------------------------------------------
# GitHub API client
# ---------------------------------------------------------------------------


def resolve_token(no_gh_cli: bool) -> Tuple[Optional[str], Optional[str]]:
    for env_name in ("GITHUB_TOKEN", "GH_TOKEN"):
        value = os.environ.get(env_name, "").strip()
        if value:
            return value, env_name
    if not no_gh_cli and shutil.which("gh"):
        try:
            completed = subprocess.run(
                ["gh", "auth", "token"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None, None
        token = completed.stdout.strip()
        if completed.returncode == 0 and token:
            return token, "gh-cli"
    return None, None


class GitHubClient:
    RETRYABLE_STATUS = {500, 502, 503, 504}

    def __init__(
        self,
        *,
        token: Optional[str],
        api_base: str = DEFAULT_API_BASE,
        timeout: float = 20.0,
        request_delay: float = 0.1,
        lang: str = DEFAULT_LANG,
    ) -> None:
        self.token = token
        self.api_base = api_base.rstrip("/")
        self.origin = self._origin(self.api_base)
        self.timeout = timeout
        self.request_delay = max(0.0, request_delay)
        self.lang = ui_lang(lang)
        self.requests = 0
        self.rate_limit: Dict[str, Any] = {
            "limit": None,
            "remaining": None,
            "reset": None,
            "reset_at": None,
        }
        self._last_request = 0.0

    @staticmethod
    def _origin(url: str) -> Tuple[str, str]:
        parsed = parse.urlparse(url)
        return (parsed.scheme.lower(), parsed.netloc.lower())

    def _resolve_url(
        self,
        path_or_url: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> str:
        if path_or_url.startswith(("http://", "https://")):
            if self._origin(path_or_url) != self.origin:
                raise DossierError(tr(self.lang, "cross_origin"))
            return path_or_url
        url = self.api_base + path_or_url
        if params:
            url += "?" + parse.urlencode(params)
        return url

    def _headers(self, accept: Optional[str]) -> Dict[str, str]:
        headers = {
            "Accept": accept or "application/vnd.github+json",
            "User-Agent": USER_AGENT,
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _throttle(self) -> None:
        if self.request_delay <= 0:
            return
        elapsed = time.monotonic() - self._last_request
        if elapsed < self.request_delay:
            time.sleep(self.request_delay - elapsed)
        self._last_request = time.monotonic()

    def _update_rate(self, headers: Any) -> None:
        if headers is None:
            return

        def get(name: str) -> Optional[str]:
            try:
                value = headers.get(name)
            except Exception:
                return None
            return str(value) if value is not None else None

        limit = get("x-ratelimit-limit")
        remaining = get("x-ratelimit-remaining")
        reset = get("x-ratelimit-reset")
        if limit is not None or remaining is not None or reset is not None:
            updated = {
                "limit": int(limit) if limit and limit.isdigit() else None,
                "remaining": int(remaining) if remaining and remaining.lstrip("-").isdigit() else None,
                "reset": int(reset) if reset and reset.isdigit() else None,
                "reset_at": None,
            }
            if updated["reset"] is not None:
                try:
                    updated["reset_at"] = (
                        datetime.fromtimestamp(updated["reset"], timezone.utc)
                        .isoformat(timespec="seconds")
                        .replace("+00:00", "Z")
                    )
                except (OverflowError, OSError, ValueError):
                    updated["reset_at"] = None
            self.rate_limit = updated

    def _message_from(self, payload: Any, raw_text: str) -> str:
        if isinstance(payload, dict) and isinstance(payload.get("message"), str):
            return payload["message"][:300]
        return normalize_whitespace(raw_text)[:300] or tr(self.lang, "unknown_error")

    def _is_rate_limited(self, status: int, headers: Any, message: str) -> bool:
        remaining = None
        retry_after = None
        try:
            remaining = headers.get("x-ratelimit-remaining") if headers else None
            retry_after = headers.get("retry-after") if headers else None
        except Exception:
            pass
        if status == 429:
            return True
        if remaining is not None and str(remaining) == "0":
            return True
        if retry_after is not None:
            return True
        lowered = message.lower()
        return "rate limit" in lowered or "abuse detection" in lowered

    def _reset_at(self, headers: Any) -> Optional[str]:
        try:
            reset = headers.get("x-ratelimit-reset") if headers else None
            retry_after = headers.get("retry-after") if headers else None
        except Exception:
            reset = None
            retry_after = None
        if reset and str(reset).isdigit():
            try:
                return (
                    datetime.fromtimestamp(int(reset), timezone.utc)
                    .isoformat(timespec="seconds")
                    .replace("+00:00", "Z")
                )
            except (OverflowError, OSError, ValueError):
                pass
        if retry_after and str(retry_after).isdigit():
            return (
                datetime.fromtimestamp(
                    time.time() + int(retry_after), timezone.utc
                )
                .isoformat(timespec="seconds")
                .replace("+00:00", "Z")
            )
        return None

    def request(
        self,
        path_or_url: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        accept: Optional[str] = None,
    ) -> Tuple[Any, Any]:
        url = self._resolve_url(path_or_url, params)
        attempts = 3
        for attempt in range(1, attempts + 1):
            self._throttle()
            self.requests += 1
            req = request.Request(url, headers=self._headers(accept), method="GET")
            status = 0
            headers: Any = None
            raw = b""
            try:
                with request.urlopen(req, timeout=self.timeout) as resp:
                    status = int(resp.getcode() or 0)
                    headers = resp.headers
                    raw = resp.read()
            except error.HTTPError as exc:
                status = int(exc.code or 0)
                headers = exc.headers
                try:
                    raw = exc.read()
                except Exception:
                    raw = b""
            except (error.URLError, TimeoutError, OSError) as exc:
                if attempt < attempts:
                    time.sleep(0.8 * attempt)
                    continue
                reason = getattr(exc, "reason", exc)
                raise GitHubError(tr(self.lang, "network_failed", reason=reason)) from exc

            self._update_rate(headers)
            text = raw.decode("utf-8", errors="replace")
            payload: Any = None
            try:
                payload = json.loads(text) if text else None
            except json.JSONDecodeError:
                payload = None
            message = self._message_from(payload, text)

            if 200 <= status < 300:
                if payload is None:
                    raise GitHubError(
                        tr(self.lang, "empty_or_non_json", status=status),
                        status=status,
                        url=url,
                    )
                return payload, headers

            if status == 401:
                raise AuthError(
                    tr(self.lang, "auth_failed"),
                    status=status,
                    url=url,
                )

            if status in (403, 429) and self._is_rate_limited(status, headers, message):
                reset_at = self._reset_at(headers)
                reset_text = (
                    tr(self.lang, "rate_limit_reset_known", reset_at=reset_at)
                    if reset_at
                    else tr(self.lang, "rate_limit_reset_unknown")
                )
                raise RateLimitError(
                    tr(self.lang, "rate_limit", reset_text=reset_text),
                    reset_at=reset_at,
                    status=status,
                    url=url,
                )

            if status in self.RETRYABLE_STATUS and attempt < attempts:
                time.sleep(0.8 * attempt)
                continue

            if status == 404:
                raise GitHubError(
                    tr(self.lang, "not_found", message=message),
                    status=404,
                    url=url,
                )

            raise GitHubError(
                tr(self.lang, "http_failed", status=status, message=message),
                status=status,
                url=url,
            )

        raise GitHubError(tr(self.lang, "retry_exhausted"))

    def paginate(
        self,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        accept: Optional[str] = None,
    ) -> Iterable[List[Any]]:
        url: Optional[str] = path
        current_params = params
        while url:
            payload, headers = self.request(url, params=current_params, accept=accept)
            if not isinstance(payload, list):
                raise GitHubError(
                    tr(self.lang, "non_list"),
                    url=url,
                )
            yield payload
            url = self._next_link(headers)
            current_params = None

    @staticmethod
    def _next_link(headers: Any) -> Optional[str]:
        if headers is None:
            return None
        try:
            link = headers.get("Link")
        except Exception:
            return None
        if not link:
            return None
        for part in str(link).split(","):
            match = re.match(r'\s*<([^>]+)>\s*;\s*rel="next"', part)
            if match:
                return match.group(1)
        return None

    def summary(self) -> Dict[str, Any]:
        return {
            "requests": self.requests,
            "authenticated": bool(self.token),
            "rate_limit": dict(self.rate_limit),
        }


# ---------------------------------------------------------------------------
# Collection and object trimming
# ---------------------------------------------------------------------------


def quote(value: str) -> str:
    return parse.quote(value, safe="")


def fetch_profile(client: GitHubClient, login: str) -> Dict[str, Any]:
    payload, _headers = client.request(f"/users/{quote(login)}")
    if not isinstance(payload, dict):
        raise GitHubError(tr(client.lang, "profile_format"))
    return payload


def fetch_all_repos(
    client: GitHubClient,
    login: str,
    repo_sort: str,
) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    params = {
        "type": "owner",
        "sort": repo_sort,
        "direction": "desc",
        "per_page": 100,
    }
    for page in client.paginate(f"/users/{quote(login)}/repos", params=params):
        results.extend(page)
    return results


def fetch_starred(client: GitHubClient, login: str) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    params = {
        "sort": "created",
        "direction": "desc",
        "per_page": 100,
    }
    for page in client.paginate(
        f"/users/{quote(login)}/starred",
        params=params,
        accept="application/vnd.github.star+json",
    ):
        for item in page:
            if not isinstance(item, dict):
                continue
            if isinstance(item.get("repo"), dict):
                results.append(
                    {
                        "starred_at": item.get("starred_at"),
                        "repo": item["repo"],
                    }
                )
            elif item.get("full_name"):
                # Some mirrors/proxies ignore star+json and return plain repository objects.
                results.append({"starred_at": None, "repo": item})
    return results


def fetch_following(
    client: GitHubClient,
    login: str,
    *,
    raw_out: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    seen = set()
    for page in client.paginate(
        f"/users/{quote(login)}/following",
        params={"per_page": 100},
    ):
        for item in page:
            if not isinstance(item, dict):
                continue
            user_login = item.get("login")
            if not isinstance(user_login, str) or not user_login:
                continue
            if user_login in seen:
                continue
            seen.add(user_login)
            if raw_out is not None:
                raw_out.append(item)
            results.append(
                {
                    "login": user_login,
                    "html_url": item.get("html_url")
                    or f"https://github.com/{user_login}",
                }
            )
    return results


def fetch_following_repos(
    client: GitHubClient,
    login: str,
    *,
    limit: int,
    repo_sort: str,
    include_forks: bool,
) -> List[Dict[str, Any]]:
    if limit <= 0:
        return []
    if include_forks:
        per_page = min(100, limit)
    else:
        # Over-fetch a little so that enough non-fork repositories remain after filtering.
        per_page = min(100, max(limit * 3, 10))
    params = {
        "type": "owner",
        "sort": repo_sort,
        "direction": "desc",
        "per_page": per_page,
    }
    collected: List[Dict[str, Any]] = []
    for page in client.paginate(f"/users/{quote(login)}/repos", params=params):
        for repo in page:
            if not isinstance(repo, dict):
                continue
            if not include_forks and repo.get("fork"):
                continue
            collected.append(repo)
            if len(collected) >= limit:
                return collected[:limit]
    return collected[:limit]


def _short_text(value: Any, limit: int = 160) -> str:
    return normalize_whitespace(value)[:limit]


def _optional_int(value: Any) -> Optional[int]:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def trim_event(event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Keep only the fields needed to describe one public GitHub event."""
    if not isinstance(event, dict):
        return None
    etype = normalize_whitespace(event.get("type"))[:60]
    if not etype:
        return None
    payload = event.get("payload")
    if not isinstance(payload, dict):
        payload = {}
    repo = event.get("repo")
    repo_name = ""
    if isinstance(repo, dict):
        repo_name = normalize_whitespace(repo.get("name"))[:200]
    meta: Dict[str, Any] = {}
    if etype == "PushEvent":
        commits = payload.get("commits")
        count = len(commits) if isinstance(commits, list) else _optional_int(payload.get("size"))
        if count is not None:
            meta["commits"] = count
        ref = normalize_whitespace(payload.get("ref"))
        for prefix in ("refs/heads/", "refs/tags/"):
            if ref.startswith(prefix):
                ref = ref[len(prefix):]
        if ref:
            meta["ref"] = ref[:120]
    elif etype in ("PullRequestEvent", "IssuesEvent", "IssueCommentEvent"):
        action = normalize_whitespace(payload.get("action"))[:30]
        if action:
            meta["action"] = action
        number = _optional_int(payload.get("number"))
        if etype == "PullRequestEvent":
            pr = payload.get("pull_request")
            if isinstance(pr, dict):
                if number is None:
                    number = _optional_int(pr.get("number"))
                title = _short_text(pr.get("title"))
                if title:
                    meta["title"] = title
                if pr.get("merged") is True:
                    meta["merged"] = True
        else:
            issue = payload.get("issue")
            if isinstance(issue, dict):
                if number is None:
                    number = _optional_int(issue.get("number"))
                title = _short_text(issue.get("title"))
                if title:
                    meta["title"] = title
        if number is not None:
            meta["number"] = number
    elif etype in ("CreateEvent", "DeleteEvent"):
        ref_type = normalize_whitespace(payload.get("ref_type"))[:30]
        ref = _short_text(payload.get("ref"), 120)
        if ref_type:
            meta["ref_type"] = ref_type
        if ref:
            meta["ref"] = ref
    elif etype == "ReleaseEvent":
        action = normalize_whitespace(payload.get("action"))[:30]
        if action:
            meta["action"] = action
        release = payload.get("release")
        if isinstance(release, dict):
            tag = _short_text(release.get("tag_name"), 100)
            name = _short_text(release.get("name"), 120)
            if tag:
                meta["tag"] = tag
            if name:
                meta["name"] = name
    elif etype == "MemberEvent":
        action = normalize_whitespace(payload.get("action"))[:30]
        if action:
            meta["action"] = action
        member = payload.get("member")
        if isinstance(member, dict):
            login = normalize_whitespace(member.get("login"))[:100]
            if login:
                meta["member"] = login
    return {
        "type": etype,
        "created_at": event.get("created_at"),
        "repo": repo_name,
        "repo_url": f"https://github.com/{repo_name}" if repo_name else None,
        "meta": meta,
    }


def fetch_public_events(
    client: GitHubClient,
    login: str,
    *,
    limit: int,
    raw_out: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Fetch up to ``limit`` public events (GitHub exposes at most 300)."""
    if limit <= 0:
        return []
    collected: List[Dict[str, Any]] = []
    for page in client.paginate(
        f"/users/{quote(login)}/events/public",
        params={"per_page": min(100, max(1, limit))},
    ):
        for item in page:
            if not isinstance(item, dict):
                continue
            trimmed = trim_event(item)
            if trimmed is not None:
                if raw_out is not None:
                    raw_out.append(item)
                collected.append(trimmed)
            if len(collected) >= limit:
                return collected[:limit]
    return collected[:limit]


def trim_profile(profile: Dict[str, Any]) -> Dict[str, Any]:
    keys = (
        "login",
        "id",
        "name",
        "bio",
        "company",
        "location",
        "blog",
        "email",
        "twitter_username",
        "hireable",
        "public_repos",
        "public_gists",
        "followers",
        "following",
        "created_at",
        "updated_at",
        "avatar_url",
        "html_url",
        "type",
    )
    return {key: profile.get(key) for key in keys}


def trim_repo(repo: Dict[str, Any]) -> Dict[str, Any]:
    license_data = repo.get("license")
    if isinstance(license_data, dict):
        license_value = {
            "key": license_data.get("key"),
            "name": license_data.get("name"),
            "spdx_id": license_data.get("spdx_id"),
        }
    else:
        license_value = None
    topics = repo.get("topics")
    if not isinstance(topics, list):
        topics = []
    return {
        "id": repo.get("id"),
        "name": repo.get("name"),
        "full_name": repo.get("full_name"),
        "html_url": repo.get("html_url"),
        "description": repo.get("description"),
        "homepage": repo.get("homepage"),
        "language": repo.get("language"),
        "topics": [str(t) for t in topics],
        "stargazers_count": repo.get("stargazers_count"),
        "forks_count": repo.get("forks_count"),
        "open_issues_count": repo.get("open_issues_count"),
        "size": repo.get("size"),
        "archived": repo.get("archived"),
        "disabled": repo.get("disabled"),
        "fork": repo.get("fork"),
        "is_template": repo.get("is_template"),
        "visibility": repo.get("visibility"),
        "default_branch": repo.get("default_branch"),
        "license": license_value,
        "created_at": repo.get("created_at"),
        "updated_at": repo.get("updated_at"),
        "pushed_at": repo.get("pushed_at"),
    }


# ---------------------------------------------------------------------------
# Optional raw API export (untrimmed GitHub objects)
# ---------------------------------------------------------------------------


def rawdata_path_for(md_path: Path) -> Path:
    """Return the raw sidecar path for a Markdown output (e.g. foo.md -> foo.raw.json)."""
    return md_path.with_suffix(".raw.json")


def raw_about() -> Dict[str, Any]:
    """Static, AI-readable metadata explaining what the raw sidecar contains."""
    return {
        "description": (
            "Untrimmed GitHub REST API response objects captured by github-user-dossier --raw. "
            "Fields inside the raw API objects are preserved as returned by GitHub; the Markdown, "
            "brief, and standard dossier JSON are separate derived outputs."
        ),
        "structure": {
            "profile": "Raw GET /users/{login} object.",
            "own_repos": "All raw GET /users/{login}/repos?type=owner objects across pagination (forks included).",
            "starred": "List of {starred_at, repo}; repo is the raw repository object from GET /users/{login}/starred.",
            "following": "Raw simple-user objects from GET /users/{login}/following.",
            "followed_users": (
                "Map keyed by login: {login, html_url, profile, profile_error, repos, repos_error, "
                "done, processed_at}. profile is the raw GET /users/{login} object; repos are the raw "
                "repository objects selected for the latest-N view."
            ),
            "activity": (
                "Raw objects from GET /users/{login}/events/public, including the full payload, "
                "up to --events (GitHub exposes at most 300 recent public events)."
            ),
        },
        "not_collected": [
            "Followers list (this tool collects followed users, not followers).",
            "README files, commit history, issue/PR/discussion bodies, releases, or contributed-repository details.",
            "Contribution graphs, organization memberships, private repositories, private email addresses, or any non-public data.",
            "Repository traffic, insights, stargazers lists, or branch/file contents.",
        ],
        "notes": [
            "Only public data returned by GitHub REST API v3 is included; fields may be absent when GitHub omits them.",
            "starred and followed_users[].repos follow the tool's pagination/latest-N options recorded under options; own_repos includes all public own repositories (including forks).",
            "Errors and partial collection are recorded in *_error fields and warnings; this is a snapshot, not a complete archive of the account.",
            "This file can contain personal data. Keep it private and follow privacy and applicable law.",
        ],
    }


def new_rawdata(login: str, options: Dict[str, Any]) -> Dict[str, Any]:
    now = utc_now()
    return {
        "schema": RAW_SCHEMA,
        "version": __version__,
        "tool": f"github-user-dossier {__version__}",
        "generated_at": now,
        "updated_at": now,
        "completed_at": None,
        "target": {
            "login": login,
            "url": f"https://github.com/{login}",
        },
        "options": dict(options),
        "related_files": {},
        "about": raw_about(),
        "warnings": [],
        "api": {},
        "counts": {},
        "profile": None,
        "own_repos": None,
        "starred": None,
        "following": None,
        "followed_users": {},
        "activity": None,
        "activity_error": None,
        "activity_fetched_at": None,
    }


def ensure_raw_followed_user(
    raw: Dict[str, Any],
    login: str,
    html_url: Optional[str] = None,
) -> Dict[str, Any]:
    """Get or initialize one raw followed-user record (used on fresh runs and resume)."""
    followed_users = raw.get("followed_users")
    if not isinstance(followed_users, dict):
        followed_users = {}
        raw["followed_users"] = followed_users
    entry = followed_users.get(login)
    if not isinstance(entry, dict):
        entry = {}
        followed_users[login] = entry
    entry.setdefault("login", login)
    entry.setdefault("html_url", html_url or f"https://github.com/{login}")
    entry.setdefault("profile", None)
    entry.setdefault("profile_error", None)
    entry.setdefault("repos", None)
    entry.setdefault("repos_error", None)
    entry.setdefault("done", False)
    entry.setdefault("processed_at", None)
    return entry


def raw_counts(raw: Dict[str, Any]) -> Dict[str, int]:
    def as_list(value: Any) -> List[Any]:
        return value if isinstance(value, list) else []

    own_repos = [repo for repo in as_list(raw.get("own_repos")) if isinstance(repo, dict)]
    starred = as_list(raw.get("starred"))
    following = as_list(raw.get("following"))
    followed_users = raw.get("followed_users")
    users = (
        [entry for entry in followed_users.values() if isinstance(entry, dict)]
        if isinstance(followed_users, dict)
        else []
    )
    return {
        "own_repos_all": len(own_repos),
        "own_repos_non_fork": sum(1 for repo in own_repos if not repo.get("fork")),
        "starred_repos": len(starred),
        "following_users": len(following),
        "followed_user_profiles": sum(
            1 for entry in users if isinstance(entry.get("profile"), dict)
        ),
        "followed_user_repos": sum(
            len(entry["repos"])
            for entry in users
            if isinstance(entry.get("repos"), list)
        ),
        "followed_users_done": sum(1 for entry in users if entry.get("done")),
        "activity_events": len(as_list(raw.get("activity"))),
    }


def raw_warnings(raw: Dict[str, Any], options: Dict[str, Any]) -> List[str]:
    warnings: List[str] = []
    if not options.get("fetch_following_profiles"):
        warnings.append(
            "Followed-user profiles were not requested (--no-following-profiles); "
            "followed_users[].profile is null."
        )
    if int(options.get("following_repos") or 0) <= 0:
        warnings.append(
            "Followed-user repositories were not requested (--following-repos 0); "
            "followed_users[].repos is null."
        )
    if int(options.get("events") or 0) <= 0:
        warnings.append("Recent public activity was not requested (--events 0); activity is null.")
    followed_users = raw.get("followed_users")
    if isinstance(followed_users, dict):
        for login in sorted(followed_users):
            entry = followed_users.get(login)
            if not isinstance(entry, dict):
                continue
            if entry.get("profile_error"):
                warnings.append(f"Profile fetch failed for @{login}: {entry['profile_error']}")
            if entry.get("repos_error"):
                warnings.append(f"Repository fetch failed for @{login}: {entry['repos_error']}")
    if raw.get("activity_error"):
        warnings.append(f"Recent public activity fetch failed: {raw['activity_error']}")
    return warnings


def finalize_rawdata(
    raw: Dict[str, Any],
    data: Dict[str, Any],
    options: Dict[str, Any],
    *,
    related_files: Optional[Dict[str, Optional[str]]] = None,
) -> None:
    raw["options"] = dict(options)
    raw["api"] = dict(data.get("api") or {})
    raw["completed_at"] = data.get("completed_at")
    raw["activity_error"] = data.get("activity_error")
    raw["activity_fetched_at"] = data.get("activity_fetched_at")
    if related_files is not None:
        raw["related_files"] = dict(related_files)
    raw["counts"] = raw_counts(raw)
    raw["warnings"] = raw_warnings(raw, options)


def save_rawdata(path: Path, raw: Dict[str, Any]) -> None:
    raw["updated_at"] = utc_now()
    atomic_write_json(path, raw)


def load_rawdata(
    path: Path,
    login: str,
    options: Dict[str, Any],
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    if not path.exists():
        raise UsageError(tr(lang, "raw_missing_on_resume", path=path))
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise UsageError(
            tr(lang, "raw_read_error", path=path, error=exc)
        ) from exc
    if not isinstance(data, dict) or data.get("schema") != RAW_SCHEMA:
        raise UsageError(tr(lang, "raw_schema", schema=RAW_SCHEMA))
    target = data.get("target") or {}
    if target.get("login") != login:
        raise UsageError(
            tr(
                lang,
                "raw_wrong_user",
                found=target.get("login"),
                login=login,
            )
        )
    old_options = data.get("options") or {}
    changed = []
    for key in FETCH_OPTION_KEYS:
        if old_options.get(key) != options.get(key):
            changed.append(
                tr(
                    lang,
                    "checkpoint_option_item",
                    key=key,
                    old=old_options.get(key),
                    new=options.get(key),
                )
            )
    if changed:
        raise UsageError(
            tr(
                lang,
                "raw_options",
                details=("；" if ui_lang(lang) == "zh" else "; ").join(changed),
            )
        )
    data.setdefault("related_files", {})
    data.setdefault("about", raw_about())
    data.setdefault("warnings", [])
    data.setdefault("counts", {})
    data.setdefault("followed_users", {})
    return data


def raw_coverage_gap(raw: Dict[str, Any], data: Dict[str, Any]) -> Optional[str]:
    """Describe the first piece of checkpoint data not covered by the raw sidecar."""
    if data.get("profile") is not None and not isinstance(raw.get("profile"), dict):
        return "profile"
    if data.get("own_repos") is not None and not isinstance(raw.get("own_repos"), list):
        return "own_repos"
    if data.get("starred") is not None and not isinstance(raw.get("starred"), list):
        return "starred"
    if data.get("following") is not None and not isinstance(raw.get("following"), list):
        return "following"
    if data.get("activity") is not None or data.get("activity_error") is not None:
        if data.get("activity") is not None and not isinstance(raw.get("activity"), list):
            return "activity"
        if (
            data.get("activity_error") is not None
            and raw.get("activity_error") != data.get("activity_error")
        ):
            return "activity_error"
    elif data.get("activity_fetched_at") and not raw.get("activity_fetched_at"):
        return "activity_fetched_at"

    raw_users = raw.get("followed_users")
    raw_users = raw_users if isinstance(raw_users, dict) else {}
    for entry in data.get("following") or []:
        if not isinstance(entry, dict):
            continue
        user_login = entry.get("login") or "?"
        raw_user = raw_users.get(user_login)
        if not isinstance(raw_user, dict):
            return f"followed_users.{user_login}"
        if entry.get("profile") is not None and not isinstance(raw_user.get("profile"), dict):
            return f"followed_users.{user_login}.profile"
        if (
            entry.get("profile_error") is not None
            and raw_user.get("profile_error") != entry.get("profile_error")
        ):
            return f"followed_users.{user_login}.profile_error"
        if entry.get("repos") is not None and not isinstance(raw_user.get("repos"), list):
            return f"followed_users.{user_login}.repos"
        if (
            entry.get("repos_error") is not None
            and raw_user.get("repos_error") != entry.get("repos_error")
        ):
            return f"followed_users.{user_login}.repos_error"
        if entry.get("done") and not raw_user.get("done"):
            return f"followed_users.{user_login}.done"

    if data.get("completed_at") and not raw.get("completed_at"):
        return "completed_at"
    return None


def repo_sort_key(repo: Dict[str, Any], repo_sort: str) -> Tuple[str, str]:
    field = SORT_FIELDS.get(repo_sort, "pushed_at")
    return (str(repo.get(field) or ""), str(repo.get("full_name") or ""))


def sort_repos(repos: Sequence[Dict[str, Any]], repo_sort: str) -> List[Dict[str, Any]]:
    return sorted(
        repos,
        key=lambda repo: repo_sort_key(repo, repo_sort),
        reverse=True,
    )


def new_dossier(login: str, options: Dict[str, Any]) -> Dict[str, Any]:
    now = utc_now()
    return {
        "schema": SCHEMA,
        "version": __version__,
        "generated_at": now,
        "updated_at": now,
        "completed_at": None,
        "target": {
            "login": login,
            "url": f"https://github.com/{login}",
        },
        "options": dict(options),
        "profile": None,
        "own_repos": None,
        "starred": None,
        "following": None,
        "activity": None,
        "activity_error": None,
        "activity_fetched_at": None,
        "changes": None,
        "api": {},
        "summary": None,
    }


def load_checkpoint(
    path: Path,
    login: str,
    options: Dict[str, Any],
    lang: str = DEFAULT_LANG,
) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise UsageError(
            tr(lang, "checkpoint_read_error", path=path, error=exc)
        ) from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise UsageError(tr(lang, "checkpoint_schema"))
    target = data.get("target") or {}
    if target.get("login") != login:
        raise UsageError(
            tr(
                lang,
                "checkpoint_wrong_user",
                found=target.get("login"),
                login=login,
            )
        )
    old_options = data.get("options") or {}
    changed = []
    for key in FETCH_OPTION_KEYS:
        # v1.x checkpoints predate --events; do not reject them for the new fetch option.
        if key == "events" and "events" not in old_options:
            continue
        if old_options.get(key) != options.get(key):
            changed.append(
                tr(
                    lang,
                    "checkpoint_option_item",
                    key=key,
                    old=old_options.get(key),
                    new=options.get(key),
                )
            )
    if changed:
        raise UsageError(
            tr(
                lang,
                "checkpoint_options",
                details=("；" if ui_lang(lang) == "zh" else "; ").join(changed),
            )
        )
    # Fill in fields missing from older checkpoints.
    data.setdefault("api", {})
    data.setdefault("summary", None)
    data.setdefault("activity", None)
    data.setdefault("activity_error", None)
    data.setdefault("activity_fetched_at", None)
    data.setdefault("changes", None)
    return data


def collect_dossier(
    client: GitHubClient,
    login: str,
    options: Dict[str, Any],
    checkpoint_path: Path,
    *,
    resume_data: Optional[Dict[str, Any]] = None,
    quiet: bool = False,
    raw_path: Optional[Path] = None,
    raw_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    data = resume_data if resume_data is not None else new_dossier(login, options)
    if resume_data is None:
        data["options"] = dict(options)
    raw: Optional[Dict[str, Any]] = None
    if raw_path is not None:
        raw = raw_data if raw_data is not None else new_rawdata(login, options)
        raw["options"] = dict(options)
    prior_requests = 0
    if resume_data is not None:
        prior_requests = int((data.get("api") or {}).get("requests") or 0)

    def log(message: str) -> None:
        if quiet:
            return
        print(message, file=sys.stderr, flush=True)

    clang = client.lang

    def checkpoint() -> None:
        new_api = client.summary()
        prior_api = data.get("api") or {}
        new_api["requests"] = prior_requests + int(new_api.get("requests") or 0)
        # Preserve facts from earlier runs when resuming: cumulative requests made with a
        # token must not be reported as anonymous, and if this run has no response yet,
        # keep the quota information recorded earlier.
        if prior_requests and prior_api.get("authenticated"):
            new_api["authenticated"] = True
        prior_rate = prior_api.get("rate_limit") or {}
        new_rate = new_api.get("rate_limit") or {}
        if all(new_rate.get(k) is None for k in ("limit", "remaining", "reset", "reset_at")) and any(
            prior_rate.get(k) is not None for k in ("limit", "remaining", "reset", "reset_at")
        ):
            new_api["rate_limit"] = prior_rate
        data["api"] = new_api
        if raw is not None and raw_path is not None:
            # Write the raw sidecar before the main checkpoint so a completed
            # checkpoint always has a covering raw sidecar next to it.
            finalize_rawdata(raw, data, options)
            save_rawdata(raw_path, raw)
        save_checkpoint(checkpoint_path, data)

    try:
        if data.get("profile") is None:
            log(tr(clang, "fetching_profile", login=login))
            profile_raw = fetch_profile(client, login)
            if raw is not None:
                raw["profile"] = profile_raw
            data["profile"] = trim_profile(profile_raw)
            checkpoint()
        else:
            log(tr(clang, "using_profile", login=login))

        if data.get("own_repos") is None:
            log(tr(clang, "fetching_own_repos"))
            repos_raw = fetch_all_repos(client, login, options["repo_sort"])
            if raw is not None:
                raw["own_repos"] = repos_raw
            data["own_repos"] = [trim_repo(repo) for repo in repos_raw]
            checkpoint()
            log(tr(clang, "fetched_own_repos", count=len(data["own_repos"])))
        else:
            log(tr(clang, "using_own_repos", count=len(data["own_repos"])))

        if data.get("starred") is None:
            log(tr(clang, "fetching_starred"))
            starred_raw = fetch_starred(client, login)
            if raw is not None:
                raw["starred"] = sorted(
                    starred_raw,
                    key=lambda item: item.get("starred_at") or "",
                    reverse=True,
                )
            starred = []
            for item in starred_raw:
                repo = trim_repo(item["repo"])
                starred.append({"starred_at": item.get("starred_at"), "repo": repo})
            starred.sort(key=lambda item: item.get("starred_at") or "", reverse=True)
            data["starred"] = starred
            checkpoint()
            log(tr(clang, "fetched_starred", count=len(data["starred"])))
        else:
            log(tr(clang, "using_starred", count=len(data["starred"])))

        if data.get("following") is None:
            log(tr(clang, "fetching_following"))
            following_raw_users: List[Dict[str, Any]] = []
            following = fetch_following(client, login, raw_out=following_raw_users)
            if raw is not None:
                raw["following"] = following_raw_users
                for item in following:
                    ensure_raw_followed_user(raw, item["login"], item.get("html_url"))
            data["following"] = [
                {
                    "login": item["login"],
                    "html_url": item.get("html_url")
                    or f"https://github.com/{item['login']}",
                    "profile": None,
                    "profile_error": None,
                    "repos": None,
                    "repos_error": None,
                    "done": False,
                }
                for item in following
            ]
            checkpoint()
            log(tr(clang, "following_count", count=len(data["following"])))
        else:
            log(tr(clang, "using_following", count=len(data["following"])))

        activity_missing = (
            options["events"] > 0
            and data.get("activity") is None
            and data.get("activity_error") is None
            and not data.get("activity_fetched_at")
        )
        if activity_missing:
            log(tr(clang, "fetching_activity", limit=options["events"]))
            raw_events: List[Dict[str, Any]] = []
            try:
                data["activity"] = fetch_public_events(
                    client,
                    login,
                    limit=options["events"],
                    raw_out=raw_events,
                )
                data["activity_error"] = None
                if raw is not None:
                    raw["activity"] = raw_events
                    raw["activity_error"] = None
            except (RateLimitError, AuthError):
                checkpoint()
                raise
            except GitHubError as exc:
                data["activity"] = []
                data["activity_error"] = str(exc)
                if raw is not None:
                    raw["activity"] = []
                    raw["activity_error"] = str(exc)
                log(tr(clang, "activity_failed", error=exc))
            data["activity_fetched_at"] = utc_now()
            if raw is not None:
                raw["activity_fetched_at"] = data["activity_fetched_at"]
            checkpoint()
            if not data.get("activity_error"):
                log(
                    tr(
                        clang,
                        "fetched_activity",
                        count=len(data["activity"] or []),
                    )
                )
        elif data.get("activity") is not None:
            log(
                tr(
                    clang,
                    "using_activity",
                    count=len(data["activity"] or []),
                )
            )

        entries = data["following"]
        total = len(entries)
        done_before = sum(1 for entry in entries if entry.get("done"))
        if done_before:
            log(tr(clang, "resume_progress", done=done_before, total=total))
        for index, entry in enumerate(entries, 1):
            if entry.get("done"):
                continue
            user_login = entry.get("login") or ""
            if not user_login:
                entry["done"] = True
                checkpoint()
                continue
            raw_user = (
                ensure_raw_followed_user(raw, user_login, entry.get("html_url"))
                if raw is not None
                else None
            )

            if (
                options["fetch_following_profiles"]
                and entry.get("profile") is None
                and entry.get("profile_error") is None
            ):
                try:
                    profile_raw = fetch_profile(client, user_login)
                    if raw_user is not None:
                        raw_user["profile"] = profile_raw
                    entry["profile"] = trim_profile(profile_raw)
                except RateLimitError:
                    checkpoint()
                    raise
                except GitHubError as exc:
                    entry["profile_error"] = str(exc)
                    if raw_user is not None:
                        raw_user["profile_error"] = str(exc)
                checkpoint()

            if (
                options["following_repos"] > 0
                and entry.get("repos") is None
                and entry.get("repos_error") is None
            ):
                try:
                    repos_raw = fetch_following_repos(
                        client,
                        user_login,
                        limit=options["following_repos"],
                        repo_sort=options["repo_sort"],
                        include_forks=options["include_forks"],
                    )
                    if raw_user is not None:
                        raw_user["repos"] = repos_raw
                    entry["repos"] = [trim_repo(repo) for repo in repos_raw]
                except RateLimitError:
                    checkpoint()
                    raise
                except GitHubError as exc:
                    entry["repos_error"] = str(exc)
                    if raw_user is not None:
                        raw_user["repos_error"] = str(exc)
                checkpoint()

            entry["done"] = True
            entry["processed_at"] = utc_now()
            if raw_user is not None:
                raw_user["done"] = True
                raw_user["processed_at"] = entry["processed_at"]
            checkpoint()

            profile = entry.get("profile") or {}
            display = profile.get("name") or user_login
            repo_count = len(entry.get("repos") or [])
            status_bits = []
            if entry.get("profile_error"):
                status_bits.append(tr(clang, "item_profile_failed"))
            if entry.get("repos_error"):
                status_bits.append(tr(clang, "item_repos_failed"))
            if not status_bits:
                status_bits.append(tr(clang, "item_projects", count=repo_count))
            status_sep = "、" if clang == "zh" else ", "
            log(
                tr(
                    clang,
                    "progress_log",
                    index=index,
                    total=total,
                    display=display,
                    login=user_login,
                    status=status_sep.join(status_bits),
                )
            )

        data["completed_at"] = utc_now()
        if raw is not None:
            raw["completed_at"] = data["completed_at"]
        checkpoint()
        return data
    except RateLimitError:
        checkpoint()
        raise
    except KeyboardInterrupt:
        checkpoint()
        raise
    except DossierError:
        checkpoint()
        raise
    except Exception:
        checkpoint()
        raise


# ---------------------------------------------------------------------------
# Summary statistics
# ---------------------------------------------------------------------------


def top_counts(counter: Counter, limit: int = 8) -> List[Dict[str, Any]]:
    return [
        {"name": name, "count": count}
        for name, count in counter.most_common(limit)
    ]


def compute_summary(data: Dict[str, Any], options: Dict[str, Any]) -> Dict[str, Any]:
    profile = data.get("profile") or {}
    own_all = list(data.get("own_repos") or [])
    own_shown = [
        repo
        for repo in own_all
        if options["include_forks"] or not repo.get("fork")
    ]
    own_sorted = sort_repos(own_shown, options["repo_sort"])
    starred_items = [
        item
        for item in (data.get("starred") or [])
        if isinstance(item, dict) and isinstance(item.get("repo"), dict)
    ]
    starred_repos = [item["repo"] for item in starred_items]
    entries = list(data.get("following") or [])
    following_repos = [
        repo
        for entry in entries
        for repo in (entry.get("repos") or [])
        if isinstance(repo, dict)
    ]
    generated_at = data.get("completed_at") or data.get("generated_at") or utc_now()

    own_languages = Counter(
        repo.get("language") for repo in own_sorted if repo.get("language")
    )
    starred_languages = Counter(
        repo.get("language") for repo in starred_repos if repo.get("language")
    )
    following_languages = Counter(
        repo.get("language") for repo in following_repos if repo.get("language")
    )
    topics: Counter = Counter()
    for repo in own_sorted + starred_repos + following_repos:
        for topic in repo.get("topics") or []:
            if topic:
                topics[str(topic)] += 1

    push_dates = [repo.get("pushed_at") for repo in own_sorted if repo.get("pushed_at")]
    star_dates = [
        item.get("starred_at") for item in starred_items if item.get("starred_at")
    ]
    profile_failures = sum(1 for entry in entries if entry.get("profile_error"))
    repo_failures = sum(1 for entry in entries if entry.get("repos_error"))
    account_age = account_age_days(profile.get("created_at"), generated_at)

    return {
        "login": data.get("target", {}).get("login"),
        "name": profile.get("name"),
        "profile_url": profile.get("html_url")
        or f"https://github.com/{data.get('target', {}).get('login')}",
        "bio": profile.get("bio"),
        "generated_at": generated_at,
        "account_created_at": profile.get("created_at"),
        "account_age_days": account_age,
        "public_repos_reported": profile.get("public_repos"),
        "own_projects_total": len(own_all),
        "own_projects_listed": len(own_sorted),
        "fork_projects_ignored": len(own_all) - len(own_sorted),
        "starred_projects": len(starred_items),
        "following_users": len(entries),
        "following_reported": profile.get("following"),
        "following_profiles_failed": profile_failures,
        "following_repos_failed": repo_failures,
        "following_repos_listed": len(following_repos),
        "following_repos_per_user": options["following_repos"],
        "following_repo_sort": options["repo_sort"],
        "include_forks": bool(options["include_forks"]),
        "top_own_languages": top_counts(own_languages),
        "top_starred_languages": top_counts(starred_languages),
        "top_following_languages": top_counts(following_languages),
        "top_topics": top_counts(topics, limit=12),
        "latest_own_push_at": max(push_dates) if push_dates else None,
        "earliest_star_at": min(star_dates) if star_dates else None,
        "latest_star_at": max(star_dates) if star_dates else None,
    }


# ---------------------------------------------------------------------------
# Snapshot comparison and activity descriptions
# ---------------------------------------------------------------------------

PROFILE_COMPARE_FIELDS = (
    "name",
    "bio",
    "company",
    "location",
    "blog",
    "email",
    "twitter_username",
    "followers",
    "following",
    "public_repos",
    "public_gists",
)
REPO_COMPARE_FIELDS = (
    "description",
    "language",
    "topics",
    "stargazers_count",
    "forks_count",
    "archived",
    "pushed_at",
)
PROFILE_FIELD_LABELS = {
    "name": ("Display name", "显示名称"),
    "bio": ("Bio", "简介"),
    "company": ("Company", "公司"),
    "location": ("Location", "所在地"),
    "blog": ("Blog or website", "博客或主页"),
    "email": ("Public email", "公开邮箱"),
    "twitter_username": ("Twitter / X", "Twitter / X"),
    "followers": ("Followers", "关注者"),
    "following": ("Following", "关注中"),
    "public_repos": ("Public repos", "公开仓库"),
    "public_gists": ("Public gists", "公开 Gist"),
}
REPO_FIELD_LABELS = {
    "description": ("Description", "简介"),
    "language": ("Language", "语言"),
    "topics": ("Topics", "主题"),
    "stargazers_count": ("Stars", "Stars"),
    "forks_count": ("Forks", "Fork"),
    "archived": ("Archived", "已归档"),
    "pushed_at": ("Last push", "最近推送"),
}
COUNT_LABELS = {
    "own_projects": ("Own projects", "自己的项目"),
    "starred": ("Starred", "Star 项目"),
    "following": ("Following", "关注中"),
    "followers": ("Followers", "关注者"),
}


def _repo_map(repos: Any) -> Dict[str, Dict[str, Any]]:
    result: Dict[str, Dict[str, Any]] = {}
    for repo in repos or []:
        if not isinstance(repo, dict):
            continue
        name = normalize_whitespace(repo.get("full_name") or repo.get("name"))
        if name:
            result[name] = repo
    return result


def _starred_map(items: Any) -> Dict[str, Dict[str, Any]]:
    result: Dict[str, Dict[str, Any]] = {}
    for item in items or []:
        if not isinstance(item, dict) or not isinstance(item.get("repo"), dict):
            continue
        repo = item["repo"]
        name = normalize_whitespace(repo.get("full_name") or repo.get("name"))
        if name:
            result[name] = item
    return result


def _following_map(entries: Any) -> Dict[str, Dict[str, Any]]:
    result: Dict[str, Dict[str, Any]] = {}
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        login = normalize_whitespace(entry.get("login"))
        if login:
            result[login] = entry
    return result


def _repo_public_entry(repo: Dict[str, Any]) -> Dict[str, Any]:
    full_name = normalize_whitespace(repo.get("full_name") or repo.get("name") or "unknown")
    return {
        "full_name": full_name,
        "html_url": repo.get("html_url") or f"https://github.com/{full_name}",
        "description": repo.get("description"),
    }


def _follow_public_entry(entry: Dict[str, Any]) -> Dict[str, Any]:
    login = normalize_whitespace(entry.get("login") or "unknown")
    profile = entry.get("profile") if isinstance(entry.get("profile"), dict) else {}
    return {
        "login": login,
        "html_url": entry.get("html_url") or f"https://github.com/{login}",
        "name": profile.get("name") if isinstance(profile, dict) else None,
    }


def load_comparison(
    path: Path,
    login: str,
    lang: str = DEFAULT_LANG,
) -> Dict[str, Any]:
    """Read and validate an earlier completed dossier used as the baseline."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise UsageError(
            tr(lang, "compare_read_error", path=path, error=exc)
        ) from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise UsageError(tr(lang, "compare_schema", schema=SCHEMA))
    target = data.get("target") if isinstance(data.get("target"), dict) else {}
    if target.get("login") != login:
        raise UsageError(
            tr(
                lang,
                "compare_wrong_user",
                found=target.get("login"),
                login=login,
            )
        )
    if not data.get("completed_at"):
        raise UsageError(tr(lang, "compare_incomplete"))
    return data


def _count_delta(before: Any, after: Any) -> Dict[str, Any]:
    delta = None
    if isinstance(before, int) and isinstance(after, int):
        delta = after - before
    return {"before": before, "after": after, "delta": delta}


def compute_changes(
    previous: Dict[str, Any],
    current: Dict[str, Any],
) -> Dict[str, Any]:
    """Compute a structured, deterministic diff between two completed snapshots."""
    prev_profile = previous.get("profile") or {}
    curr_profile = current.get("profile") or {}
    prev_own = _repo_map(previous.get("own_repos"))
    curr_own = _repo_map(current.get("own_repos"))
    prev_star = _starred_map(previous.get("starred"))
    curr_star = _starred_map(current.get("starred"))
    prev_follow = _following_map(previous.get("following"))
    curr_follow = _following_map(current.get("following"))

    profile_changed: Dict[str, Dict[str, Any]] = {}
    for field in PROFILE_COMPARE_FIELDS:
        old = prev_profile.get(field)
        new = curr_profile.get(field)
        if old != new:
            profile_changed[field] = {"from": old, "to": new}

    own_added = [
        _repo_public_entry(curr_own[name])
        for name in sorted(set(curr_own) - set(prev_own))
    ]
    own_removed = [
        _repo_public_entry(prev_own[name])
        for name in sorted(set(prev_own) - set(curr_own))
    ]
    own_updated = []
    for name in sorted(set(prev_own) & set(curr_own)):
        old_repo = prev_own[name]
        new_repo = curr_own[name]
        changed: Dict[str, Dict[str, Any]] = {}
        for field in REPO_COMPARE_FIELDS:
            old = old_repo.get(field)
            new = new_repo.get(field)
            if old != new:
                changed[field] = {"from": old, "to": new}
        if changed:
            own_updated.append(
                {
                    "full_name": name,
                    "html_url": new_repo.get("html_url")
                    or old_repo.get("html_url")
                    or f"https://github.com/{name}",
                    "changes": changed,
                }
            )

    def star_entry(item: Dict[str, Any]) -> Dict[str, Any]:
        repo = item.get("repo") or {}
        entry = _repo_public_entry(repo)
        entry["starred_at"] = item.get("starred_at")
        return entry

    star_added = [
        star_entry(curr_star[name]) for name in sorted(set(curr_star) - set(prev_star))
    ]
    star_removed = [
        star_entry(prev_star[name]) for name in sorted(set(prev_star) - set(curr_star))
    ]
    follow_added = [
        _follow_public_entry(curr_follow[name])
        for name in sorted(set(curr_follow) - set(prev_follow))
    ]
    follow_removed = [
        _follow_public_entry(prev_follow[name])
        for name in sorted(set(prev_follow) - set(curr_follow))
    ]

    counts = {
        "own_projects": _count_delta(len(prev_own), len(curr_own)),
        "starred": _count_delta(len(prev_star), len(curr_star)),
        "following": _count_delta(len(prev_follow), len(curr_follow)),
        "followers": _count_delta(
            prev_profile.get("followers"), curr_profile.get("followers")
        ),
    }
    has_changes = bool(
        profile_changed
        or own_added
        or own_removed
        or own_updated
        or star_added
        or star_removed
        or follow_added
        or follow_removed
    )
    return {
        "compared_with": {
            "login": previous.get("target", {}).get("login"),
            "generated_at": previous.get("generated_at"),
            "completed_at": previous.get("completed_at"),
            "version": previous.get("version"),
        },
        "has_changes": has_changes,
        "counts": counts,
        "profile": {"changed": profile_changed},
        "own_repos": {
            "added": own_added,
            "removed": own_removed,
            "updated": own_updated,
        },
        "starred": {"added": star_added, "removed": star_removed},
        "following": {"added": follow_added, "removed": follow_removed},
    }


def event_detail(event: Dict[str, Any], lang: str = "en") -> str:
    """Render a human-readable description of a trimmed public event."""
    etype = str(event.get("type") or "Event")
    meta = event.get("meta") if isinstance(event.get("meta"), dict) else {}
    action = normalize_whitespace(meta.get("action"))
    number = meta.get("number")
    title = normalize_whitespace(meta.get("title"))
    target = ""
    if etype == "ReleaseEvent":
        target = normalize_whitespace(meta.get("tag") or meta.get("name"))
    elif etype in ("CreateEvent", "DeleteEvent"):
        target = normalize_whitespace(meta.get("ref"))
    num_text = f" #{number}" if number is not None else ""

    def zh_text() -> str:
        if etype == "PushEvent":
            parts = []
            commits = meta.get("commits")
            if isinstance(commits, int):
                parts.append(f"推送 {commits} 个提交")
            ref = normalize_whitespace(meta.get("ref"))
            if ref:
                if parts:
                    return f"向 {ref} 推送 {commits} 个提交"
                return f"向 {ref} 推送了代码"
            return " ".join(parts) if parts else "推送了代码"
        if etype == "WatchEvent":
            return "Star 了仓库"
        if etype == "ForkEvent":
            return "Fork 了仓库"
        if etype == "PullRequestEvent":
            act = "merged" if action == "closed" and meta.get("merged") is True else action
            verb = {
                "opened": "打开",
                "closed": "关闭",
                "reopened": "重新打开",
                "merged": "合并",
            }.get(act, act or "更新")
            suffix = f"：{title}" if title else ""
            return f"{verb} PR{num_text}{suffix}"
        if etype == "IssuesEvent":
            verb = {
                "opened": "打开",
                "closed": "关闭",
                "reopened": "重新打开",
            }.get(action, action or "更新")
            suffix = f"：{title}" if title else ""
            return f"{verb} issue{num_text}{suffix}"
        if etype == "IssueCommentEvent":
            verb = {
                "created": "评论",
                "edited": "编辑评论",
                "deleted": "删除评论",
            }.get(action, f"{action or '更新'}评论")
            suffix = f"：{title}" if title else ""
            return f"{verb} issue{num_text}{suffix}"
        if etype in ("CreateEvent", "DeleteEvent"):
            ref_type = normalize_whitespace(meta.get("ref_type")) or "对象"
            ref_type_zh = {
                "repository": "仓库",
                "branch": "分支",
                "tag": "标签",
            }.get(ref_type, ref_type)
            base = f"{'创建' if etype == 'CreateEvent' else '删除'}{ref_type_zh}"
            return f"{base} {target}" if target else base
        if etype == "ReleaseEvent":
            verb = "发布" if action in ("", "published") else action
            return f"{verb} release" + (f" {target}" if target else "")
        if etype == "PublicEvent":
            return "将仓库设为公开"
        if etype == "MemberEvent":
            member = normalize_whitespace(meta.get("member"))
            if action == "removed":
                return f"移除协作者 @{member}" if member else "移除协作者"
            return f"添加协作者 @{member}" if member else "添加协作者"
        return etype

    def en_text() -> str:
        if etype == "PushEvent":
            parts = []
            commits = meta.get("commits")
            if isinstance(commits, int):
                parts.append(f"{commits} commit" + ("" if commits == 1 else "s"))
            ref = normalize_whitespace(meta.get("ref"))
            if ref:
                parts.append(f"to {ref}")
            return " ".join(parts) if parts else "pushed commits"
        if etype == "WatchEvent":
            return "starred the repository"
        if etype == "ForkEvent":
            return "forked the repository"
        if etype == "PullRequestEvent":
            act = "merged" if action == "closed" and meta.get("merged") is True else action
            verb = act or "updated"
            suffix = f": {title}" if title else ""
            return f"{verb} PR{num_text}{suffix}"
        if etype == "IssuesEvent":
            verb = action or "updated"
            suffix = f": {title}" if title else ""
            return f"{verb} issue{num_text}{suffix}"
        if etype == "IssueCommentEvent":
            if action == "created":
                verb = "commented on"
            elif action == "edited":
                verb = "edited a comment on"
            elif action == "deleted":
                verb = "deleted a comment on"
            else:
                verb = f"{action or 'updated'} a comment on"
            suffix = f": {title}" if title else ""
            return f"{verb} issue{num_text}{suffix}"
        if etype in ("CreateEvent", "DeleteEvent"):
            ref_type = normalize_whitespace(meta.get("ref_type")) or "object"
            base = f"{'created' if etype == 'CreateEvent' else 'deleted'} {ref_type}"
            return f"{base} {target}" if target else base
        if etype == "ReleaseEvent":
            verb = action or "published"
            return f"{verb} release" + (f" {target}" if target else "")
        if etype == "PublicEvent":
            return "made the repository public"
        if etype == "MemberEvent":
            member = normalize_whitespace(meta.get("member"))
            if action == "removed":
                return f"removed @{member} as collaborator" if member else "removed a collaborator"
            return f"added @{member} as collaborator" if member else "added a collaborator"
        return etype

    if lang == "zh":
        return zh_text()
    if lang == "both":
        return f"{en_text()} / {zh_text()}"
    return en_text()


# ---------------------------------------------------------------------------
# Markdown rendering (English = standard; Chinese = auxiliary; both = bilingual)
# ---------------------------------------------------------------------------


def profile_name(profile: Optional[Dict[str, Any]], login: str) -> str:
    if profile and profile.get("name"):
        return str(profile["name"])
    return login


def repo_flags(repo: Dict[str, Any], lang: str = DEFAULT_LANG) -> str:
    flags = []
    if repo.get("fork"):
        flags.append("Fork")
    if repo.get("archived"):
        flags.append("Archived")
    if repo.get("is_template"):
        flags.append("Template")
    if repo.get("disabled"):
        flags.append("Disabled")
    if not flags:
        return "—"
    return "、".join(flags) if lang == "zh" else ", ".join(flags)


def top_list_text(items: Sequence[Dict[str, Any]], lang: str = DEFAULT_LANG) -> str:
    if not items:
        return "—"
    if lang == "zh":
        return "、".join(f"`{escape_md(item['name'])}`（{item['count']}）" for item in items)
    return ", ".join(f"`{escape_md(item['name'])}` ({item['count']})" for item in items)


def sort_label(repo_sort: str, lang: str) -> str:
    return SORT_LABELS["zh" if lang == "zh" else "en"].get(repo_sort, repo_sort)


def render_markdown(data: Dict[str, Any], options: Dict[str, Any]) -> str:
    summary = compute_summary(data, options)
    data["summary"] = summary
    profile = data.get("profile") or {}
    login = str(data.get("target", {}).get("login") or profile.get("login") or "")
    profile_url = profile.get("html_url") or f"https://github.com/{login}"
    name = profile_name(profile, login)
    generated_at = summary["generated_at"]
    desc_chars = options["desc_chars"]
    lang = str(options.get("lang") or DEFAULT_LANG)
    if lang not in LANG_CHOICES:
        lang = DEFAULT_LANG
    zh_only = lang == "zh"
    both = lang == "both"
    sort_en = sort_label(options["repo_sort"], "en")
    sort_zh = sort_label(options["repo_sort"], "zh")
    include_forks = bool(options["include_forks"])
    forks_en = "forks included" if include_forks else "forks excluded"
    forks_zh = "含 Fork" if include_forks else "排除 Fork"
    following_n = options["following_repos"]
    events_requested = int(options.get("events") or 0)
    activity_raw = data.get("activity")
    activity = activity_raw if isinstance(activity_raw, list) else None
    activity_error = data.get("activity_error")
    activity_fetched_at = data.get("activity_fetched_at")
    changes = data.get("changes") if isinstance(data.get("changes"), dict) else None
    synthetic = bool(data.get("synthetic_example"))

    own_all = list(data.get("own_repos") or [])
    own_shown = sort_repos(
        [
            repo
            for repo in own_all
            if include_forks or not repo.get("fork")
        ],
        options["repo_sort"],
    )
    ignored_forks = len(own_all) - len(own_shown)
    starred_items = [
        item
        for item in (data.get("starred") or [])
        if isinstance(item, dict) and isinstance(item.get("repo"), dict)
    ]
    entries = list(data.get("following") or [])
    profiles_failed = summary["following_profiles_failed"]
    repos_failed = summary["following_repos_failed"]

    def pick(en: str, zh: str) -> str:
        if zh_only:
            return zh
        if both:
            return f"{en} / {zh}"
        return en

    def label(en: str, zh: str) -> str:
        if en == zh:
            return en
        return pick(en, zh)

    def par(text: str) -> str:
        return f"（{text}）" if zh_only else f"({text})"

    def plural(count: int, singular: str, plural_form: str) -> str:
        return f"{count} {singular if count == 1 else plural_form}"

    lines: List[str] = []
    add = lines.append

    def add_h2(en: str, zh: str) -> None:
        if both:
            add(f"## {en}")
            add("")
            add(f"*{zh}*")
        else:
            add(f"## {pick(en, zh)}")
        add("")

    def add_para(en: str, zh: str) -> None:
        if zh_only:
            add(zh)
        elif both:
            add(en)
            add("")
            add(f"*{zh}*")
        else:
            add(en)
        add("")

    def add_note(label_en: str, label_zh: str, en: str, zh: str) -> None:
        """A prose bullet: English primary, Chinese as a nested auxiliary bullet in `both` mode."""
        if zh_only:
            add(f"- **{label_zh}**：{zh}")
        elif both:
            add(f"- **{label_en} / {label_zh}**: {en}")
            add(f"  - 中文：{zh}")
        else:
            add(f"- **{label_en}**: {en}")

    def bullet(label_en: str, label_zh: str, value: str) -> None:
        """A label + data bullet (bilingual label in `both` mode)."""
        if zh_only:
            add(f"- **{label_zh}**：{value}")
        else:
            add(f"- **{label(label_en, label_zh)}**: {value}")

    def kv(label_en: str, label_zh: str, value: str) -> None:
        """One-line key/value bullet with a bilingual label in `both` mode."""
        bullet(label_en, label_zh, value)

    def sub_bullet(label_en: str, label_zh: str, value: str) -> None:
        if zh_only:
            add(f"  - **{label_zh}**：{value}")
        else:
            add(f"  - **{label(label_en, label_zh)}**: {value}")

    def field_label(field: str) -> str:
        en, zh = PROFILE_FIELD_LABELS.get(field, (field, field))
        return label(en, zh)

    def repo_field_label(field: str) -> str:
        en, zh = REPO_FIELD_LABELS.get(field, (field, field))
        return label(en, zh)

    def change_value(value: Any) -> str:
        if value is None:
            return "—"
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, int):
            return fmt_num(value)
        if isinstance(value, list):
            if not value:
                return "—"
            shown = [escape_md(str(item)) for item in value[:8]]
            text = ", ".join(shown)
            if len(value) > 8:
                text += "…"
            return text
        text = normalize_whitespace(value)
        if len(text) > 140:
            text = text[:139].rstrip() + "…"
        return escape_md(text)

    def join_limited(items: Sequence[str]) -> str:
        shown = list(items[:MAX_COMPARE_ITEMS])
        text = "; ".join(shown)
        if len(items) > MAX_COMPARE_ITEMS:
            omitted = len(items) - MAX_COMPARE_ITEMS
            text += pick(
                f" … +{omitted} more (see JSON changes)",
                f" ……另有 {omitted} 项（见 JSON changes）",
            )
        return text

    def count_change_text(counts: Dict[str, Any], key: str) -> str:
        item = counts.get(key) or {}
        before = item.get("before")
        after = item.get("after")
        delta = item.get("delta")
        before_text = fmt_num(before) if isinstance(before, int) else "—"
        after_text = fmt_num(after) if isinstance(after, int) else "—"
        if isinstance(delta, int):
            return f"{before_text} → {after_text} ({delta:+d})"
        return f"{before_text} → {after_text}"

    if zh_only:
        no_desc = "（无简介）"
    elif both:
        no_desc = "No description / （无简介）"
    else:
        no_desc = "No description"

    # ------------------------------------------------------------------ title
    if zh_only:
        add(f"# GitHub 用户画像素材：{escape_md(name)}（@{login}）")
    elif both:
        add(f"# GitHub User Dossier: {escape_md(name)} (@{login})")
        add("")
        add(f"*GitHub 用户画像素材：{escape_md(name)}（@{login}）*")
    else:
        add(f"# GitHub User Dossier: {escape_md(name)} (@{login})")
    add("")

    source_en = "synthetic demo data (no network requests)" if synthetic else "GitHub REST API v3"
    source_zh = "合成演示数据（无网络请求）" if synthetic else "GitHub REST API v3"
    if zh_only:
        if synthetic:
            add(
                f"> 由 **github-user-dossier v{__version__}** 使用**虚构演示数据**生成，"
                "仅用于说明输出格式，不对应任何真实 GitHub 账号、仓库或个人。"
            )
        else:
            add(
                f"> 由 **github-user-dossier v{__version__}** 采集 GitHub 公开数据生成，"
                "供 AI / 人工分析参考。"
            )
        add(">")
        add(
            f"> 采集完成：{generated_at} · 数据来源：{source_zh} · "
            f"目标账号：[@{escape_md(login)}]({profile_url})"
        )
    elif both:
        if synthetic:
            add(
                f"> Generated from **synthetic demonstration data** by **github-user-dossier "
                f"v{__version__}**; not a real GitHub account, repository, or person."
            )
            add(
                f"> 中文：由 **github-user-dossier v{__version__}** 使用**虚构演示数据**生成；"
                "不对应任何真实 GitHub 账号、仓库或个人。"
            )
        else:
            add(
                f"> Generated from public GitHub data by **github-user-dossier v{__version__}** "
                "for AI / human analysis."
            )
            add(
                f"> 中文：由 **github-user-dossier v{__version__}** 采集 GitHub 公开数据生成，"
                "供 AI / 人工分析参考。"
            )
        add(">")
        add(
            f"> Completed: {generated_at} · Source: {source_en} · "
            f"Target: [@{escape_md(login)}]({profile_url})"
        )
        add(
            f"> 中文：采集完成：{generated_at} · 数据来源：{source_zh} · "
            f"目标账号：[@{escape_md(login)}]({profile_url})"
        )
    else:
        if synthetic:
            add(
                f"> Generated from **synthetic demonstration data** by **github-user-dossier "
                f"v{__version__}**; not a real GitHub account, repository, or person."
            )
        else:
            add(
                f"> Generated from public GitHub data by **github-user-dossier v{__version__}** "
                "for AI / human analysis."
            )
        add(">")
        add(
            f"> Completed: {generated_at} · Source: {source_en} · "
            f"Target: [@{escape_md(login)}]({profile_url})"
        )
    add("")

    # --------------------------------------------------------------- 0. 速览
    add_h2("0. Overview (Quick Context for AI)", "0. 速览（给 AI 的快速上下文）")

    bio = normalize_whitespace(profile.get("bio"))
    if zh_only:
        account_tail = f"自述：{escape_md(bio)}" if bio else "未填写个人简介"
        add(f"- **账号**：{escape_md(name)}（@{login}）— {account_tail}")
    else:
        account_tail = escape_md(bio) if bio else label("No bio provided", "未填写个人简介")
        add(f"- **{label('Account', '账号')}**: {escape_md(name)} (@{login}) — {account_tail}")

    created_date = format_date(profile.get("created_at"))
    age = format_age(profile.get("created_at"), generated_at, lang)
    latest_push = format_date(summary.get("latest_own_push_at"))
    if zh_only:
        add(f"- **账号创建**：{created_date}（{age}） · **最近公开项目推送**：{latest_push}")
    else:
        add(
            f"- **{label('Account created', '账号创建')}**: {created_date} {par(age)} · "
            f"**{label('Latest public project push', '最近公开项目推送')}**: {latest_push}"
        )

    if zh_only:
        own_bits = f"{len(own_all)} 个公开仓库，展示 {len(own_shown)} 个"
        if ignored_forks:
            own_bits += f"（忽略 {ignored_forks} 个 Fork；`--include-forks` 可包含）"
        add(f"- **自己的项目**：{own_bits}")
    elif both:
        own_bits = (
            f"{plural(len(own_all), 'public repository', 'public repositories')}; "
            f"{len(own_shown)} shown / "
            f"{len(own_all)} 个公开仓库，展示 {len(own_shown)} 个"
        )
        if ignored_forks:
            own_bits += (
                f" ({plural(ignored_forks, 'fork repository', 'fork repositories')} ignored; "
                "`--include-forks` includes them / "
                f"忽略 {ignored_forks} 个 Fork；`--include-forks` 可包含)"
            )
        add(f"- **Own projects / 自己的项目**: {own_bits}")
    else:
        own_bits = (
            f"{plural(len(own_all), 'public repository', 'public repositories')}; "
            f"{len(own_shown)} shown"
        )
        if ignored_forks:
            own_bits += (
                f" ({plural(ignored_forks, 'fork repository', 'fork repositories')} ignored; "
                "pass `--include-forks` to include)"
            )
        add(f"- **Own projects**: {own_bits}")

    if zh_only:
        add(f"- **Star 过的项目**：{len(starred_items)} 个")
    else:
        add(f"- **{label('Starred projects', 'Star 过的项目')}**: {len(starred_items)}")

    if zh_only:
        add(
            f"- **关注用户**：{len(entries)} 个关注用户 · 资料失败 {profiles_failed} 个 · "
            f"项目获取失败 {repos_failed} 个"
        )
    elif both:
        add(
            f"- **Following / 关注用户**: {plural(len(entries), 'followed user', 'followed users')} · "
            f"profile failures {profiles_failed} · repo failures {repos_failed} / "
            f"{len(entries)} 个关注用户 · 资料失败 {profiles_failed} 个 · "
            f"项目获取失败 {repos_failed} 个"
        )
    else:
        add(
            f"- **Following**: {plural(len(entries), 'followed user', 'followed users')} · "
            f"profile failures {profiles_failed} · repo failures {repos_failed}"
        )

    if zh_only:
        add(
            f"- **数据规模**：每个关注用户展示最近 {following_n} 个公开项目"
            f"（按 **{sort_zh}** 倒序，{forks_zh}）"
        )
    elif both:
        add(
            f"- **Data scope / 数据规模**: latest {plural(following_n, 'public project', 'public projects')} "
            "per followed user "
            f"(sorted by **{sort_en}**, descending; {forks_en} / 按 **{sort_zh}** 倒序，{forks_zh})"
        )
    else:
        add(
            f"- **Data scope**: latest {plural(following_n, 'public project', 'public projects')} "
            "per followed user "
            f"(sorted by **{sort_en}**, descending; {forks_en})"
        )

    if activity is not None:
        kv(
            "Recent public activity",
            "最近公开动态",
            pick(
                f"{len(activity)} public events",
                f"{len(activity)} 条公开动态",
            ),
        )

    kv(
        "Top languages (own projects)",
        "主要语言（自己的项目）",
        top_list_text(summary["top_own_languages"], lang),
    )
    kv(
        "Top languages (starred projects)",
        "主要语言（Star 项目）",
        top_list_text(summary["top_starred_languages"], lang),
    )
    kv(
        "Top topics (own + starred + followed projects)",
        "高频主题（项目 + Star + 关注对象项目）",
        top_list_text(summary["top_topics"], lang),
    )
    kv(
        "Starred between",
        "Star 时间范围",
        f"{format_date(summary.get('earliest_star_at'))} → {format_date(summary.get('latest_star_at'))}",
    )
    add("")

    if zh_only:
        add("**机器可读速览（与同名 JSON 中的 `summary` 一致）**")
    elif both:
        add(
            "**Machine-readable summary / 机器可读速览** "
            "(matches `summary` in the sibling JSON / 与同名 JSON 中的 `summary` 一致)"
        )
    else:
        add("**Machine-readable summary** (matches `summary` in the sibling JSON)")
    add("")
    add("````json")
    add(json.dumps(summary, ensure_ascii=False, indent=2))
    add("````")
    add("")

    if zh_only:
        add("**给 AI 的分析提示（是检查清单，不是事实结论）**")
    elif both:
        add(
            "**Analysis prompts for AI / 给 AI 的分析提示** "
            "(checklist, not conclusions / 是检查清单，不是事实结论)"
        )
    else:
        add("**Analysis prompts for AI (checklist, not conclusions)**")
    add("")
    add_note(
        "Technical interests",
        "技术兴趣",
        "Compare languages and topics across own projects and starred projects. "
        "Identify long-running themes versus one-off bookmarks.",
        "对比“自己的项目”与“Star 项目”的语言、Topics，看哪些是长期主线、哪些只是收藏或临时兴趣。",
    )
    add_note(
        "Following circle",
        "关注圈层",
        "Languages and topics in followed users' latest projects can hint at learning sources or peers. "
        "A follow count alone does not measure engagement.",
        "关注用户的最新项目语言 / 主题，能提示其学习对象或社交圈；关注数量本身不等于投入程度。",
    )
    add_note(
        "Activity & stage",
        "活跃度与阶段",
        "Use account creation date, latest public push, and starred date range to distinguish early exploration, "
        "ongoing maintenance, and recent activity.",
        "结合账号创建时间、最近 push、Star 时间范围，判断是早期探索、持续维护还是近期活跃。",
    )
    add_note(
        "Project nature",
        "项目性质",
        "Separate original work from forks. Stars are heavily affected by distribution and do not establish quality "
        "on their own. Treat missing descriptions with caution.",
        "区分原创与 Fork；Star 数受传播影响大，不能单独代表质量；缺少简介的项目需谨慎解读。",
    )
    add_note(
        "Avoid over-inference",
        "不要过度推断",
        "Public data is not a person's true personality. Do not treat missing data as a negative signal, "
        "and do not infer sensitive personal attributes.",
        "公开资料不等于真实人格；不要把缺少数据当作负面信号，也不要推断敏感个人属性。",
    )
    add_note(
        "Recent activity & change",
        "最近动态与变化",
        "The public events feed is a partial, recent window (at most 300 events); absence of events is "
        "not absence of work. Use `--compare` snapshots to study change over time instead of reading "
        "trends from a single snapshot.",
        "公开事件流只是近期、有限的窗口（最多 300 条事件）；没有动态不等于没有工作。"
        "判断变化趋势应使用 `--compare` 对比多次快照，而不是依赖单一快照。",
    )
    add("")

    # ----------------------------------------------------------- 1. 个人资料
    add_h2("1. Profile", "1. 个人资料")
    add(f"| {label('Field', '字段')} | {label('Value', '内容')} |")
    add("| --- | --- |")
    add(f"| {label('Display name', '显示名称')} | {escape_md(profile.get('name') or '—')} |")
    add(f"| {label('Login', '登录名')} | [@{escape_md(login)}]({profile_url}) |")
    add(f"| {label('Bio', '简介')} | {escape_md(bio) if bio else '—'} |")
    add(f"| {label('Company', '公司')} | {escape_md(profile.get('company') or '—')} |")
    add(f"| {label('Location', '所在地')} | {escape_md(profile.get('location') or '—')} |")
    blog = profile.get("blog")
    add(f"| {label('Blog or website', '博客或主页')} | {escape_md(blog) if blog else '—'} |")
    twitter = profile.get("twitter_username")
    twitter_value = ("@" + escape_md(twitter)) if twitter else "—"
    add(f"| Twitter / X | {twitter_value} |")
    add(f"| {label('Public email', '公开邮箱')} | {escape_md(profile.get('email') or '—')} |")
    add(f"| {label('Followers', '关注者')} | {fmt_num(profile.get('followers'))} |")
    add(f"| {label('Following', '关注中')} | {fmt_num(profile.get('following'))} |")
    add(
        f"| {label('Public repos & gists', '公开仓库与 Gist')} | "
        f"{fmt_num(profile.get('public_repos'))} / {fmt_num(profile.get('public_gists'))} |"
    )
    created_cell = f"{created_date}{par(age)}" if zh_only else f"{created_date} {par(age)}"
    add(f"| {label('Account created', '账号创建')} | {created_cell} |")
    add(f"| {label('Profile last updated', '资料最近更新')} | {format_date(profile.get('updated_at'))} |")
    add(f"| {label('Account type', '账号类型')} | {escape_md(profile.get('type') or '—')} |")
    add("")

    # --------------------------------------------------- 2. 自己的公开项目
    add_h2(
        f"2. Own Public Projects ({len(own_shown)})",
        f"2. 他自己的公开项目（{len(own_shown)}）",
    )
    en_intro = (
        f"{plural(len(own_all), 'public repository', 'public repositories')} in total; "
        f"the table shows {len(own_shown)}, "
        f"sorted by **{sort_en}** in descending order."
    )
    if ignored_forks:
        en_intro += (
            f" {plural(ignored_forks, 'fork repository', 'fork repositories')} ignored "
            "(pass `--include-forks` to include them)."
        )
    zh_intro = (
        f"公开仓库共 {len(own_all)} 个；下表展示 {len(own_shown)} 个，"
        f"按 **{sort_zh}** 倒序。"
    )
    if ignored_forks:
        zh_intro += f" 已忽略 {ignored_forks} 个 Fork 仓库（使用 `--include-forks` 可包含）。"
    add_para(en_intro, zh_intro)

    if own_shown:
        add(
            f"| {label('Project', '项目')} | {label('Description', '简介')} | "
            f"{label('Language', '语言')} | {label('Topics', '主题')} | ⭐ | "
            f"{label('Forks', 'Fork')} | {label('Created', '创建')} | "
            f"{label('Last push', '最近推送')} | {label('Status', '状态')} |"
        )
        add("| --- | --- | --- | --- | ---: | ---: | --- | --- | --- |")
        for repo in own_shown:
            full_name = repo.get("full_name") or repo.get("name") or "unknown"
            url = repo.get("html_url") or f"https://github.com/{full_name}"
            add(
                "| [{}]({}) | {} | {} | {} | {} | {} | {} | {} | {} |".format(
                    escape_md(full_name),
                    url,
                    clip_text(repo.get("description"), desc_chars, no_desc),
                    escape_md(repo.get("language") or "—"),
                    format_topics(repo.get("topics")),
                    fmt_num(repo.get("stargazers_count")),
                    fmt_num(repo.get("forks_count")),
                    format_date(repo.get("created_at")),
                    format_date(repo.get("pushed_at")),
                    repo_flags(repo, lang),
                )
            )
    else:
        add_para(
            "(No public original projects to display; try `--include-forks` to include forks, "
            "or check whether this account has public repositories.)",
            "（没有可展示的公开原创项目；可尝试加 `--include-forks` 查看 Fork 仓库，"
            "或确认该账号是否有公开仓库。）",
        )
    add("")

    # --------------------------------------------------------- 3. Star 项目
    add_h2(
        f"3. Starred Projects ({len(starred_items)})",
        f"3. Star 过的项目（{len(starred_items)}）",
    )
    add_para(
        "Sorted by starred date, newest first. Starred repositories usually reflect interests, "
        "learning materials, and tool bookmarks; they do not imply the user contributed to them.",
        "按 Star 时间倒序；Star 列表通常反映兴趣、学习资料与工具收藏，不等于本人参与开发。",
    )
    if starred_items:
        add(
            f"| {label('Project', '项目')} | {label('Description', '简介')} | "
            f"{label('Language', '语言')} | {label('Topics', '主题')} | ⭐ | "
            f"{label('Forks', 'Fork')} | {label('Status', '状态')} | "
            f"{label('Starred at', 'Star 时间')} |"
        )
        add("| --- | --- | --- | --- | ---: | ---: | --- | --- |")
        for item in starred_items:
            repo = item["repo"]
            full_name = repo.get("full_name") or repo.get("name") or "unknown"
            url = repo.get("html_url") or f"https://github.com/{full_name}"
            add(
                "| [{}]({}) | {} | {} | {} | {} | {} | {} | {} |".format(
                    escape_md(full_name),
                    url,
                    clip_text(repo.get("description"), desc_chars, no_desc),
                    escape_md(repo.get("language") or "—"),
                    format_topics(repo.get("topics")),
                    fmt_num(repo.get("stargazers_count")),
                    fmt_num(repo.get("forks_count")),
                    repo_flags(repo, lang),
                    format_date(item.get("starred_at")),
                )
            )
    else:
        add_para(
            "(No public starred repositories.)",
            "（没有 Star 过的公开项目。）",
        )
    add("")

    # --------------------------------------------------------- 4. 关注用户
    add_h2(
        f"4. Followed Users ({len(entries)})",
        f"4. 关注的用户（{len(entries)}）",
    )
    en_follow = (
        f"Each followed user lists their latest "
        f"{plural(following_n, 'public project', 'public projects')} "
        f"(sorted by **{sort_en}**, descending; {forks_en})."
    )
    zh_follow = (
        f"每个关注用户展示最近 {following_n} 个公开项目"
        f"（按 **{sort_zh}** 倒序，{forks_zh}）。"
    )
    if options["fetch_following_profiles"]:
        en_follow += (
            f" Profile fetch failures: {profiles_failed}; project fetch failures: {repos_failed}; "
            "failed entries are marked below."
        )
        zh_follow += (
            f" 资料获取失败 {profiles_failed} 个、项目获取失败 {repos_failed} 个；"
            "失败项会在下方单独标注。"
        )
    else:
        en_follow += " Followed users' profiles were not fetched (`--no-following-profiles`)."
        zh_follow += " 未采集关注用户的个人资料（`--no-following-profiles`）。"
    add_para(en_follow, zh_follow)
    if not entries:
        add_para(
            "(No followed users, or the following list is not public.)",
            "（没有关注任何用户，或关注列表未公开。）",
        )
    for index, entry in enumerate(entries, 1):
        user_login = str(entry.get("login") or "unknown")
        user_profile = entry.get("profile") or {}
        display = profile_name(user_profile, user_login)
        user_url = (
            user_profile.get("html_url")
            or entry.get("html_url")
            or f"https://github.com/{user_login}"
        )
        add(f"### {index}. [{escape_md(display)} (@{escape_md(user_login)})]({user_url})")
        add("")
        if entry.get("profile_error"):
            bullet("Profile fetch failed", "资料获取失败", escape_md(entry["profile_error"]))
        elif user_profile:
            user_bio = normalize_whitespace(user_profile.get("bio"))
            bullet("Bio", "简介", escape_md(user_bio) if user_bio else "—")
            en_meta: List[str] = []
            zh_meta: List[str] = []
            if user_profile.get("followers") is not None:
                en_meta.append(f"Followers {fmt_num(user_profile.get('followers'))}")
                zh_meta.append(f"关注者 {fmt_num(user_profile.get('followers'))}")
            if user_profile.get("public_repos") is not None:
                en_meta.append(f"Public repos {fmt_num(user_profile.get('public_repos'))}")
                zh_meta.append(f"公开项目 {fmt_num(user_profile.get('public_repos'))}")
            if user_profile.get("company"):
                en_meta.append(f"Company {escape_md(user_profile['company'])}")
                zh_meta.append(f"公司 {escape_md(user_profile['company'])}")
            if user_profile.get("location"):
                en_meta.append(f"Location {escape_md(user_profile['location'])}")
                zh_meta.append(f"地区 {escape_md(user_profile['location'])}")
            if zh_only:
                meta_value = " · ".join(zh_meta) if zh_meta else "已采集（无额外字段）"
            elif both:
                if en_meta:
                    meta_value = " · ".join(en_meta) + " / " + " · ".join(zh_meta)
                else:
                    meta_value = "fetched (no extra fields) / 已采集（无额外字段）"
            else:
                meta_value = " · ".join(en_meta) if en_meta else "fetched (no extra fields)"
            bullet("Stats", "资料", meta_value)
        else:
            if zh_only:
                bullet("Profile", "资料", "未采集个人资料（`--no-following-profiles`）")
            elif both:
                bullet(
                    "Profile",
                    "资料",
                    "not fetched (`--no-following-profiles`) / 未采集个人资料（`--no-following-profiles`）",
                )
            else:
                bullet("Profile", "资料", "not fetched (`--no-following-profiles`)")

        repos = entry.get("repos")
        if entry.get("repos_error"):
            bullet(
                "Latest public projects fetch failed",
                "最新公开项目获取失败",
                escape_md(entry["repos_error"]),
            )
        elif following_n <= 0:
            if zh_only:
                bullet("Latest public projects", "最新公开项目", "未采集（`--following-repos 0`）")
            elif both:
                bullet(
                    "Latest public projects",
                    "最新公开项目",
                    "not collected (`--following-repos 0`) / 未采集（`--following-repos 0`）",
                )
            else:
                bullet("Latest public projects", "最新公开项目", "not collected (`--following-repos 0`)")
        elif repos:
            if zh_only:
                add(
                    f"- **最新公开项目**（{len(repos)} 个；按 **{sort_zh}** 倒序，{forks_zh}）："
                )
            elif both:
                add(
                    f"- **Latest public projects / 最新公开项目** ({len(repos)}; sorted by "
                    f"**{sort_en}**, descending; {forks_en} / {len(repos)} 个；"
                    f"按 **{sort_zh}** 倒序，{forks_zh}):"
                )
            else:
                add(
                    f"- **Latest public projects** ({len(repos)}; sorted by **{sort_en}**, "
                    f"descending; {forks_en}):"
                )
            for repo in repos:
                full_name = repo.get("full_name") or repo.get("name") or "unknown"
                url = repo.get("html_url") or f"https://github.com/{full_name}"
                fork_note = " · Fork" if repo.get("fork") else ""
                description = clip_text(repo.get("description"), desc_chars, no_desc)
                stars = fmt_num(repo.get("stargazers_count"))
                forks = fmt_num(repo.get("forks_count"))
                pushed = format_date(repo.get("pushed_at"))
                language = escape_md(repo.get("language") or "—")
                if zh_only:
                    add(
                        f"  - **[{escape_md(full_name)}]({url})**{fork_note} — {description}"
                        f"（`{language}` · ⭐ {stars} · Fork {forks} · 最近推送 {pushed}）"
                    )
                elif both:
                    add(
                        f"  - **[{escape_md(full_name)}]({url})**{fork_note} — {description}"
                        f" (`{language}` · ⭐ {stars} · Fork {forks} · last push / 最近推送 {pushed})"
                    )
                else:
                    add(
                        f"  - **[{escape_md(full_name)}]({url})**{fork_note} — {description}"
                        f" (`{language}` · ⭐ {stars} · Fork {forks} · last push {pushed})"
                    )
        elif following_n > 0:
            if zh_only:
                if include_forks:
                    note = "（没有可展示的公开项目）"
                else:
                    note = "（没有可展示的非 Fork 公开项目；`--include-forks` 可包含 Fork）"
                bullet("Latest public projects", "最新公开项目", note)
            elif both:
                if include_forks:
                    note = "(no public projects to display / 没有可展示的公开项目)"
                else:
                    note = (
                        "(no public non-fork projects to display; `--include-forks` includes forks / "
                        "没有可展示的非 Fork 公开项目；`--include-forks` 可包含 Fork)"
                    )
                bullet("Latest public projects", "最新公开项目", note)
            else:
                if include_forks:
                    note = "(no public projects to display)"
                else:
                    note = "(no public non-fork projects to display; `--include-forks` includes forks)"
                bullet("Latest public projects", "最新公开项目", note)
        add("")
    if entries:
        add("")

    # --------------------------------------------------- 5. 最近公开动态
    if (
        events_requested > 0
        or activity is not None
        or activity_error
        or activity_fetched_at
    ):
        activity_count = len(activity) if activity is not None else 0
        add_h2(
            f"5. Recent Public Activity ({activity_count})",
            f"5. 最近公开动态（{activity_count}）",
        )
        if events_requested > 0:
            add_para(
                f"GitHub's public events feed, newest first (up to {events_requested} events requested; "
                "GitHub exposes at most 300 events from its recent window). This is a partial activity "
                "signal, not a complete work log.",
                f"GitHub 公开事件流，按时间倒序（本次请求最多 {events_requested} 条；GitHub 仅提供最近窗口内"
                "最多 300 条公开事件）。这只是局部的活跃信号，不是完整工作日志。",
            )
        else:
            add_para(
                "GitHub's public events feed, newest first (GitHub exposes at most 300 events from its "
                "recent window). This is a partial activity signal, not a complete work log.",
                "GitHub 公开事件流，按时间倒序（GitHub 仅提供最近窗口内最多 300 条公开事件）。"
                "这只是局部的活跃信号，不是完整工作日志。",
            )
        if activity_error:
            bullet("Activity fetch failed", "动态获取失败", escape_md(activity_error))
        if activity is None:
            if not activity_error:
                add_note(
                    "Legacy checkpoint",
                    "旧断点",
                    "Recent activity was not collected in this snapshot. Use `--refresh` to collect it "
                    "(`--events N`), or `--events 0` to disable this section.",
                    "该快照未采集最近公开动态。使用 `--refresh` 重新采集（`--events N`），"
                    "或用 `--events 0` 关闭本节。",
                )
        elif not activity:
            if not activity_error:
                add_para(
                    "No recent public events were returned by the API.",
                    "API 未返回最近公开动态。",
                )
        else:
            type_counter = Counter(
                str(item.get("type") or "Event")
                for item in activity
                if isinstance(item, dict)
            )
            type_items = [
                {"name": name, "count": count}
                for name, count in type_counter.most_common()
            ]
            bullet("Event types", "事件类型", top_list_text(type_items, lang))
            dates = sorted(
                str(item.get("created_at"))
                for item in activity
                if isinstance(item, dict) and item.get("created_at")
            )
            if dates:
                bullet(
                    "Activity window",
                    "时间范围",
                    f"{format_date(dates[0])} → {format_date(dates[-1])}",
                )
            if zh_only:
                add("- **最近动态**：")
            elif both:
                add("- **Latest events / 最近动态**:")
            else:
                add("- **Latest events**:")
            for item in activity:
                if not isinstance(item, dict):
                    continue
                etype = str(item.get("type") or "Event")
                repo_name = normalize_whitespace(item.get("repo"))
                repo_url = str(item.get("repo_url") or "")
                if repo_name and repo_url:
                    repo_part = f" · [{escape_md(repo_name)}]({repo_url})"
                elif repo_name:
                    repo_part = f" · {escape_md(repo_name)}"
                else:
                    repo_part = ""
                detail = escape_md(event_detail(item, lang))
                add(
                    f"  - {format_date(item.get('created_at'))} · **{escape_md(etype)}**"
                    f"{repo_part} — {detail}"
                )
        if lines and lines[-1] != "":
            add("")

    # --------------------------------------------------- 6. 快照变化
    if changes is not None:
        add_h2("6. Changes Since Previous Snapshot", "6. 与上一次快照相比的变化")
        compared = changes.get("compared_with") or {}
        baseline_time = (
            compared.get("completed_at") or compared.get("generated_at") or "—"
        )
        baseline_version = compared.get("version") or "—"
        add_para(
            f"Baseline: snapshot at {baseline_time} (github-user-dossier v{baseline_version}). "
            "Only public data present in both snapshots is compared; a difference may reflect new "
            "activity, edits, deletions, or visibility changes.",
            f"基线：{baseline_time} 的快照（github-user-dossier v{baseline_version}）。"
            "仅对比两次快照中都存在的公开数据；差异可能来自新增动态、编辑、删除或可见性变化。",
        )
        if not changes.get("has_changes"):
            add_para(
                "No changes detected in profile fields, own repositories, starred repositories, or followed users.",
                "资料、自己的项目、Star 项目与关注用户均未检测到变化。",
            )
        else:
            counts = changes.get("counts") or {}
            for key in ("own_projects", "starred", "following", "followers"):
                item = counts.get(key) or {}
                if item.get("before") is None and item.get("after") is None:
                    continue
                count_en, count_zh = COUNT_LABELS.get(key, (key, key))
                bullet(count_en, count_zh, count_change_text(counts, key))

            profile_changed = (changes.get("profile") or {}).get("changed") or {}
            if profile_changed:
                if zh_only:
                    add("- **资料变化**：")
                elif both:
                    add("- **Profile changes / 资料变化**:")
                else:
                    add("- **Profile changes**:")
                for field in PROFILE_COMPARE_FIELDS:
                    if field not in profile_changed:
                        continue
                    delta = profile_changed[field] or {}
                    add(
                        f"  - **{field_label(field)}**: "
                        f"{change_value(delta.get('from'))} → {change_value(delta.get('to'))}"
                    )

            def repo_line(entry: Dict[str, Any]) -> str:
                name = str(entry.get("full_name") or "unknown")
                url = entry.get("html_url") or f"https://github.com/{name}"
                desc = clip_text(entry.get("description"), 100, no_desc)
                return f"[{escape_md(name)}]({url}) — {desc}"

            own_changes = changes.get("own_repos") or {}
            own_added = own_changes.get("added") or []
            own_removed = own_changes.get("removed") or []
            own_updated = own_changes.get("updated") or []
            if own_added or own_removed or own_updated:
                if zh_only:
                    add("- **自己的项目**：")
                elif both:
                    add("- **Own repositories / 自己的项目**:")
                else:
                    add("- **Own repositories**:")
                if own_added:
                    sub_bullet(
                        "Added",
                        "新增",
                        join_limited([repo_line(entry) for entry in own_added]),
                    )
                if own_removed:
                    sub_bullet(
                        "Removed",
                        "移除",
                        join_limited([repo_line(entry) for entry in own_removed]),
                    )
                if own_updated:
                    updated_items = []
                    for entry in own_updated:
                        name = str(entry.get("full_name") or "unknown")
                        url = entry.get("html_url") or f"https://github.com/{name}"
                        parts = []
                        entry_changes = entry.get("changes") or {}
                        for field in REPO_COMPARE_FIELDS:
                            if field in entry_changes:
                                delta = entry_changes[field] or {}
                                parts.append(
                                    f"{repo_field_label(field)} "
                                    f"{change_value(delta.get('from'))} → "
                                    f"{change_value(delta.get('to'))}"
                                )
                        if not parts:
                            continue
                        updated_items.append(
                            f"[{escape_md(name)}]({url}) ({'; '.join(parts)})"
                        )
                    if updated_items:
                        sub_bullet("Updated", "更新", join_limited(updated_items))

            def starred_line(entry: Dict[str, Any]) -> str:
                name = str(entry.get("full_name") or "unknown")
                url = entry.get("html_url") or f"https://github.com/{name}"
                desc = clip_text(entry.get("description"), 100, no_desc)
                starred_at = format_date(entry.get("starred_at"))
                return f"[{escape_md(name)}]({url}) — {desc} (⭐ {starred_at})"

            starred_changes = changes.get("starred") or {}
            star_added = starred_changes.get("added") or []
            star_removed = starred_changes.get("removed") or []
            if star_added or star_removed:
                if zh_only:
                    add("- **Star 项目**：")
                elif both:
                    add("- **Starred repositories / Star 项目**:")
                else:
                    add("- **Starred repositories**:")
                if star_added:
                    sub_bullet(
                        "Added",
                        "新增",
                        join_limited([starred_line(entry) for entry in star_added]),
                    )
                if star_removed:
                    sub_bullet(
                        "Removed",
                        "移除",
                        join_limited([starred_line(entry) for entry in star_removed]),
                    )

            following_changes = changes.get("following") or {}
            follow_added = following_changes.get("added") or []
            follow_removed = following_changes.get("removed") or []
            if follow_added or follow_removed:
                if zh_only:
                    add("- **关注用户**：")
                elif both:
                    add("- **Followed users / 关注用户**:")
                else:
                    add("- **Followed users**:")

                def follow_line(entry: Dict[str, Any]) -> str:
                    login = str(entry.get("login") or "unknown")
                    url = entry.get("html_url") or f"https://github.com/{login}"
                    name = normalize_whitespace(entry.get("name"))
                    link = f"[@{escape_md(login)}]({url})"
                    if not name:
                        return link
                    if zh_only:
                        return f"{link}（{escape_md(name)}）"
                    return f"{link} ({escape_md(name)})"

                if follow_added:
                    sub_bullet(
                        "Added",
                        "新增",
                        join_limited([follow_line(entry) for entry in follow_added]),
                    )
                if follow_removed:
                    sub_bullet(
                        "Removed",
                        "移除",
                        join_limited([follow_line(entry) for entry in follow_removed]),
                    )
        if lines and lines[-1] != "":
            add("")

    # --------------------------------------------------- 数据采集说明与局限
    api_info = data.get("api") or {}
    rate = api_info.get("rate_limit") or {}
    add_h2("Data Collection Notes & Limitations", "数据采集说明与局限")

    bullet("Completed at", "采集完成时间", generated_at)
    if synthetic:
        tool_en = "synthetic demo data (fictional; no network requests)"
        tool_zh = "虚构演示数据（未发起网络请求）"
    else:
        tool_en = "read-only public data"
        tool_zh = "只读公开数据"
    if zh_only:
        bullet("Tool", "工具", f"github-user-dossier v{__version__}（{tool_zh}）")
    elif both:
        bullet(
            "Tool",
            "工具",
            f"github-user-dossier v{__version__} ({tool_en} / {tool_zh})",
        )
    else:
        bullet("Tool", "工具", f"github-user-dossier v{__version__} ({tool_en})")

    option_items = [
        f"`following_repos={options['following_repos']}`",
        f"`repo_sort={options['repo_sort']}`",
        f"`include_forks={'true' if options['include_forks'] else 'false'}`",
        f"`fetch_following_profiles={'true' if options['fetch_following_profiles'] else 'false'}`",
        f"`desc_chars={desc_chars}`",
        f"`events={events_requested}`",
        f"`lang={lang}`",
    ]
    option_sep = "、" if zh_only else ", "
    bullet("Collection options", "采集选项", option_sep.join(option_items))

    def api_sentence(which: str) -> str:
        if synthetic:
            if which == "zh":
                return "0 次（虚构演示；未发起任何网络请求）。"
            return "0 requests (synthetic demonstration; no network request was made)."
        count = api_info.get("requests")
        if which == "zh":
            text = f"{count if count is not None else '未知'} 次"
            if api_info.get("authenticated") is not None:
                text += "（" + ("已认证 token" if api_info.get("authenticated") else "匿名请求") + "）"
            if rate.get("remaining") is not None and rate.get("limit") is not None:
                text += f"；最近一次响应配额剩余 {rate.get('remaining')}/{rate.get('limit')}"
                if rate.get("reset_at"):
                    text += f"（重置时间 {rate['reset_at']}）"
            return text + "。"
        noun = "request" if count == 1 else "requests"
        text = f"{count if count is not None else 'unknown'} {noun}"
        if api_info.get("authenticated") is not None:
            text += " (" + ("authenticated token" if api_info.get("authenticated") else "anonymous") + ")"
        if rate.get("remaining") is not None and rate.get("limit") is not None:
            text += (
                f"; remaining quota from the latest response: "
                f"{rate.get('remaining')}/{rate.get('limit')}"
            )
            if rate.get("reset_at"):
                text += f" (resets at {rate['reset_at']})"
        return text + "."

    add_note(
        "GitHub API requests",
        "GitHub API 请求",
        api_sentence("en"),
        api_sentence("zh"),
    )
    add_note(
        "Sorting & truncation",
        "排序与截断",
        "Own projects and followed users' latest projects are sorted by the selected field in "
        "descending order; starred projects are sorted by starred date, newest first; Markdown "
        f"descriptions are clipped to {desc_chars} characters (`0` = unlimited), while full "
        "`description` values stay in the JSON.",
        "自己的项目与关注对象的最新项目按所选字段倒序；Star 项目按 Star 时间倒序；"
        f"Markdown 中简介最多 {desc_chars} 字符（`0` 表示不截断），"
        "完整 `description` 保留在 JSON 中。",
    )
    add_note(
        "Public data boundary",
        "公开数据边界",
        "Public GitHub profiles and repositories only. Private repositories, private follows, "
        "internal organization information, contact details beyond public profile fields, and "
        "any non-public data are not included.",
        "只包含 GitHub 公开资料与公开仓库；不包含私有仓库、私有关注、"
        "组织内部信息、邮箱以外的联系方式或任何未公开数据。",
    )
    add_note(
        "Snapshot nature",
        "快照性质",
        "Following lists, starred lists, star counts, and repository states are public snapshots "
        "taken at collection time and may change; accounts may hide follows or delete repositories, "
        "so visible counts can differ from profile counters.",
        "关注列表、Star 列表、Star 数和项目状态都是采集时刻的公开快照，之后可能变化；"
        "账号可能隐藏关注列表或删除仓库，导致实际可见数量与资料页计数不同。",
    )
    add_note(
        "Not collected",
        "未采集内容",
        "README bodies, commit history, issues / PRs / discussions, contribution graphs, and "
        "organization memberships were not read; therefore this document cannot establish code "
        "quality, real personality, or sensitive personal attributes.",
        "未读取 README 正文、提交历史、Issue / PR / 讨论、贡献日历或组织成员关系；"
        "因此不能据此判断代码质量、真实人格或敏感个人属性。",
    )
    if any(entry.get("profile_error") or entry.get("repos_error") for entry in entries):
        add_note(
            "Failure items",
            "失败项",
            "Profile / project fetch failures for followed users are marked in their sections; "
            "detailed errors are kept in the JSON.",
            "关注用户中的资料 / 项目获取失败已在对应小节标注；JSON 中保留具体错误信息。",
        )
    add("")
    add("---")
    add("")
    if synthetic:
        if zh_only:
            add(
                "*本文档为虚构演示示例，由合成数据生成，不对应任何真实 GitHub 账号、仓库或个人。*"
            )
        elif both:
            add(
                "*Fictional demonstration data generated from synthetic demo data; no real GitHub "
                "account, repository, or person is described.*"
            )
            add("")
            add(
                "*中文：本文档为虚构演示示例，由合成数据生成，不对应任何真实 GitHub 账号、仓库或个人。*"
            )
        else:
            add(
                "*Fictional demonstration data generated from synthetic demo data; no real GitHub "
                "account, repository, or person is described.*"
            )
    elif zh_only:
        add(
            "*本文档由程序自动生成；请结合原始 JSON 与 GitHub 页面自行核验。"
            "仅用于合法、尊重隐私的分析场景。*"
        )
    elif both:
        add(
            "*This document was generated automatically; verify it against the source JSON and "
            "GitHub pages. Use only for lawful, privacy-respecting analysis.*"
        )
        add("")
        add(
            "*中文：本文档由程序自动生成；请结合原始 JSON 与 GitHub 页面自行核验。"
            "仅用于合法、尊重隐私的分析场景。*"
        )
    else:
        add(
            "*This document was generated automatically; verify it against the source JSON and "
            "GitHub pages. Use only for lawful, privacy-respecting analysis.*"
        )
    add("")
    return "\n".join(lines).rstrip() + "\n"


def brief_path_for(md_path: Path) -> Path:
    """Return the sibling ``<stem>.brief.md`` path for a dossier Markdown path."""
    return md_path.with_name(f"{md_path.stem}.brief.md")


def render_brief(
    data: Dict[str, Any],
    options: Dict[str, Any],
    main_name: str = "",
) -> str:
    """Render a compact digest for context-limited AI use.

    The brief follows the same language rules as the full dossier, but intentionally
    omits most details (full star list, followed-user repositories, full descriptions).
    """
    summary = compute_summary(data, options)
    profile = data.get("profile") or {}
    login = str(data.get("target", {}).get("login") or profile.get("login") or "")
    profile_url = profile.get("html_url") or f"https://github.com/{login}"
    name = profile_name(profile, login)
    generated_at = summary["generated_at"]
    lang = str(options.get("lang") or DEFAULT_LANG)
    if lang not in LANG_CHOICES:
        lang = DEFAULT_LANG
    zh_only = lang == "zh"
    both = lang == "both"
    synthetic = bool(data.get("synthetic_example"))
    sort_en = sort_label(options["repo_sort"], "en")
    sort_zh = sort_label(options["repo_sort"], "zh")
    include_forks = bool(options["include_forks"])
    forks_en = "forks included" if include_forks else "forks excluded"
    forks_zh = "含 Fork" if include_forks else "排除 Fork"
    events_requested = int(options.get("events") or 0)
    activity_raw = data.get("activity")
    activity = activity_raw if isinstance(activity_raw, list) else None
    activity_error = data.get("activity_error")
    activity_fetched_at = data.get("activity_fetched_at")
    changes = data.get("changes") if isinstance(data.get("changes"), dict) else None

    own_all = list(data.get("own_repos") or [])
    own_shown = sort_repos(
        [
            repo
            for repo in own_all
            if include_forks or not repo.get("fork")
        ],
        options["repo_sort"],
    )
    starred_items = [
        item
        for item in (data.get("starred") or [])
        if isinstance(item, dict) and isinstance(item.get("repo"), dict)
    ]
    entries = list(data.get("following") or [])
    profiles_failed = summary["following_profiles_failed"]
    repos_failed = summary["following_repos_failed"]

    def pick(en: str, zh: str) -> str:
        if zh_only:
            return zh
        if both:
            return f"{en} / {zh}"
        return en

    def label(en: str, zh: str) -> str:
        if en == zh:
            return en
        return pick(en, zh)

    def plural(count: int, singular: str, plural_form: str) -> str:
        return f"{count} {singular if count == 1 else plural_form}"

    if zh_only:
        no_desc = "（无简介）"
    elif both:
        no_desc = "No description / （无简介）"
    else:
        no_desc = "No description"

    lines: List[str] = []
    add = lines.append

    def add_h2(en: str, zh: str) -> None:
        if both:
            add(f"## {en}")
            add("")
            add(f"*{zh}*")
        else:
            add(f"## {pick(en, zh)}")
        add("")

    def bullet(label_en: str, label_zh: str, value: str) -> None:
        if zh_only:
            add(f"- **{label_zh}**：{value}")
        else:
            add(f"- **{label(label_en, label_zh)}**: {value}")

    def add_para(en: str, zh: str) -> None:
        if zh_only:
            add(zh)
        elif both:
            add(en)
            add("")
            add(f"*{zh}*")
        else:
            add(en)
        add("")

    def add_note(label_en: str, label_zh: str, en: str, zh: str) -> None:
        if zh_only:
            add(f"- **{label_zh}**：{zh}")
        elif both:
            add(f"- **{label_en} / {label_zh}**: {en}")
            add(f"  - 中文：{zh}")
        else:
            add(f"- **{label_en}**: {en}")

    # ------------------------------------------------------------------ title
    if zh_only:
        add(f"# GitHub 用户简报：{escape_md(name)}（@{login}）")
    elif both:
        add(f"# GitHub User Brief: {escape_md(name)} (@{login})")
        add("")
        add(f"*GitHub 用户简报：{escape_md(name)}（@{login}）*")
    else:
        add(f"# GitHub User Brief: {escape_md(name)} (@{login})")
    add("")

    main_ref = f"`{main_name}`" if main_name else "the full dossier"
    main_ref_zh = f"`{main_name}`" if main_name else "完整档案"
    if zh_only:
        add(
            f"> 由完整档案（{main_ref_zh}）压缩而成的 AI 分析简报 · 快照：{generated_at} · "
            f"github-user-dossier v{__version__}"
        )
    elif both:
        add(
            f"> Compact digest distilled from the full dossier ({main_ref}) · "
            f"Snapshot: {generated_at} · github-user-dossier v{__version__}"
        )
        add(
            f"> 中文：由完整档案（{main_ref_zh}）压缩而成的 AI 分析简报 · 快照：{generated_at} · "
            f"github-user-dossier v{__version__}"
        )
    else:
        add(
            f"> Compact digest distilled from the full dossier ({main_ref}) · "
            f"Snapshot: {generated_at} · github-user-dossier v{__version__}"
        )
    add("")
    if synthetic:
        if zh_only:
            add(
                "> **虚构演示数据**：本简报使用合成数据生成，不对应任何真实 GitHub 账号、仓库或个人。"
            )
        elif both:
            add(
                "> **Fictional demonstration data**: generated from synthetic demo data; not a real "
                "GitHub account, repository, or person."
            )
            add(
                "> 中文：**虚构演示数据**：本简报使用合成数据生成，"
                "不对应任何真实 GitHub 账号、仓库或个人。"
            )
        else:
            add(
                "> **Fictional demonstration data**: generated from synthetic demo data; not a real "
                "GitHub account, repository, or person."
            )
        add("")

    # ------------------------------------------------------------ quick facts
    bio = normalize_whitespace(profile.get("bio"))
    if zh_only:
        account_tail = f"自述：{escape_md(bio)}" if bio else "未填写个人简介"
        add(f"- **账号**：{escape_md(name)}（@{login}）— {account_tail}")
    else:
        account_tail = escape_md(bio) if bio else label("No bio provided", "未填写个人简介")
        add(f"- **{label('Account', '账号')}**: {escape_md(name)} (@{login}) — {account_tail}")

    own_n = len(own_shown)
    en_snapshot = (
        f"{plural(own_n, 'own project', 'own projects')} · {len(starred_items)} starred · "
        f"{plural(len(entries), 'followed user', 'followed users')}"
    )
    zh_snapshot = f"{own_n} 个自己的项目 · {len(starred_items)} 个 Star · {len(entries)} 个关注用户"
    if activity is not None:
        en_snapshot += f" · {plural(len(activity), 'recent event', 'recent events')}"
        zh_snapshot += f" · {len(activity)} 条最近动态"
    bullet(
        "Snapshot",
        "快照",
        pick(en_snapshot, zh_snapshot),
    )

    if activity is not None and activity:
        type_counter = Counter(
            str(item.get("type") or "Event")
            for item in activity
            if isinstance(item, dict)
        )
        type_items = [
            {"name": type_name, "count": count}
            for type_name, count in type_counter.most_common()
        ]
        bullet(
            "Recent event types",
            "最近动态类型",
            top_list_text(type_items, lang),
        )

    if changes is not None:
        if changes.get("has_changes"):
            counts = changes.get("counts") or {}
            parts_en: List[str] = []
            parts_zh: List[str] = []

            def add_change(en_text: str, zh_text: str) -> None:
                parts_en.append(en_text)
                parts_zh.append(zh_text)

            own = changes.get("own_repos") or {}
            own_added_n = len(own.get("added") or [])
            own_removed_n = len(own.get("removed") or [])
            own_updated_n = len(own.get("updated") or [])
            if own_added_n or own_removed_n or own_updated_n:
                add_change(
                    f"own repos +{own_added_n}/-{own_removed_n}/~{own_updated_n}",
                    f"自己的项目 +{own_added_n}/-{own_removed_n}/~{own_updated_n}",
                )
            starred = changes.get("starred") or {}
            star_added_n = len(starred.get("added") or [])
            star_removed_n = len(starred.get("removed") or [])
            if star_added_n or star_removed_n:
                add_change(
                    f"starred +{star_added_n}/-{star_removed_n}",
                    f"Star +{star_added_n}/-{star_removed_n}",
                )
            following = changes.get("following") or {}
            follow_added_n = len(following.get("added") or [])
            follow_removed_n = len(following.get("removed") or [])
            if follow_added_n or follow_removed_n:
                add_change(
                    f"following +{follow_added_n}/-{follow_removed_n}",
                    f"关注用户 +{follow_added_n}/-{follow_removed_n}",
                )
            profile_changed_n = len(
                (changes.get("profile") or {}).get("changed") or {}
            )
            if profile_changed_n:
                add_change(
                    f"profile fields changed: {profile_changed_n}",
                    f"资料字段变化：{profile_changed_n}",
                )
            for key in ("own_projects", "starred", "following", "followers"):
                item = counts.get(key) or {}
                delta = item.get("delta")
                if not isinstance(delta, int) or delta == 0:
                    continue
                label_en, label_zh = COUNT_LABELS.get(key, (key, key))
                add_change(f"{label_en} {delta:+d}", f"{label_zh} {delta:+d}")
            changed_en = "; ".join(parts_en) if parts_en else "changes detected"
            changed_zh = "；".join(parts_zh) if parts_zh else "检测到变化"
            bullet(
                "Changes since previous snapshot",
                "与上一次快照相比",
                pick(changed_en, changed_zh),
            )
        else:
            bullet(
                "Changes since previous snapshot",
                "与上一次快照相比",
                pick("no changes detected", "未检测到变化"),
            )

    add("")

    # ------------------------------------------------------------ own projects
    add_h2(f"Own projects ({own_n})", f"自己的项目（{own_n}）")
    if own_shown:
        shown_own = own_shown[:12]
        for repo in shown_own:
            full_name = repo.get("full_name") or repo.get("name") or "unknown"
            url = repo.get("html_url") or f"https://github.com/{full_name}"
            desc = clip_text(repo.get("description"), 120, no_desc)
            language = escape_md(repo.get("language") or "—")
            stars = fmt_num(repo.get("stargazers_count"))
            pushed = format_date(repo.get("pushed_at"))
            push_label = pick("last push", "最近推送")
            add(
                f"- **[{escape_md(full_name)}]({url})** — {desc} "
                f"(`{language}` · ⭐ {stars} · {push_label} {pushed})"
            )
        if own_n > len(shown_own):
            add_para(
                f"… {own_n - len(shown_own)} more own projects in the full dossier.",
                f"……另有 {own_n - len(shown_own)} 个自己的项目，见完整档案。",
            )
    else:
        add_para(
            "(No public original projects to display.)",
            "（没有可展示的公开原创项目。）",
        )
    add("")

    # --------------------------------------------------------- starred signals
    add_h2("Starred signals", "Star 信号")
    if starred_items:
        bullet(
            "Top starred languages",
            "Star 项目主要语言",
            top_list_text(summary["top_starred_languages"][:5], lang),
        )
        bullet(
            "Top topics (own + starred + followed projects)",
            "高频主题（项目 + Star + 关注对象项目）",
            top_list_text(summary["top_topics"][:8], lang),
        )
        bullet(
            "Starred between",
            "Star 时间范围",
            f"{format_date(summary.get('earliest_star_at'))} → {format_date(summary.get('latest_star_at'))}",
        )
        add_note(
            "Reading note",
            "解读提示",
            "Starred repositories are bookmarks and interest signals, not authored work.",
            "Star 项目是收藏与兴趣信号，不是本人参与开发的成果。",
        )

        ranked = sorted(
            starred_items,
            key=lambda item: (
                int(item["repo"].get("stargazers_count") or 0),
                str(item["repo"].get("full_name") or ""),
            ),
            reverse=True,
        )[:8]
        if zh_only:
            add("- **Stars 最高的收藏**：")
        elif both:
            add("- **Most-starred bookmarks / Stars 最高的收藏**:")
        else:
            add("- **Most-starred bookmarks**:")
        for item in ranked:
            repo = item["repo"]
            full_name = repo.get("full_name") or repo.get("name") or "unknown"
            url = repo.get("html_url") or f"https://github.com/{full_name}"
            desc = clip_text(repo.get("description"), 90, no_desc)
            language = escape_md(repo.get("language") or "—")
            stars = fmt_num(repo.get("stargazers_count"))
            add(
                f"  - **[{escape_md(full_name)}]({url})** — {desc} (`{language}` · ⭐ {stars})"
            )
        if zh_only:
            add("- **最近 Star**：")
        elif both:
            add("- **Most recent stars / 最近 Star**:")
        else:
            add("- **Most recent stars**:")
        for item in starred_items[:5]:
            repo = item["repo"]
            full_name = repo.get("full_name") or repo.get("name") or "unknown"
            url = repo.get("html_url") or f"https://github.com/{full_name}"
            add(f"  - **[{escape_md(full_name)}]({url})** — {format_date(item.get('starred_at'))}")
    else:
        add_para(
            "(No public starred repositories.)",
            "（没有 Star 过的公开项目。）",
        )
    add("")

    # -------------------------------------------------------- following signals
    add_h2("Following signals", "关注信号")
    if entries:
        bullet(
            "Followed users",
            "关注用户",
            pick(
                f"{len(entries)} followed users · profile failures {profiles_failed} · repo failures {repos_failed}",
                f"{len(entries)} 个关注用户 · 资料失败 {profiles_failed} 个 · 项目获取失败 {repos_failed} 个",
            ),
        )
        bullet(
            "Languages in followed users' latest projects",
            "关注对象最新项目的主要语言",
            top_list_text(summary["top_following_languages"][:5], lang),
        )
        large_follows = []
        for entry in entries:
            entry_profile = entry.get("profile") if isinstance(entry.get("profile"), dict) else {}
            followers = entry_profile.get("followers")
            if isinstance(followers, int):
                large_follows.append((followers, entry, entry_profile))
        if large_follows:
            large_follows.sort(key=lambda item: (-item[0], str(item[1].get("login") or "")))
            if zh_only:
                add("- **关注者最多的关注对象**：")
            elif both:
                add("- **Largest followed accounts / 关注者最多的关注对象**:")
            else:
                add("- **Largest followed accounts**:")
            for followers_count, entry, entry_profile in large_follows[:8]:
                user_login = str(entry.get("login") or "unknown")
                url = entry.get("html_url") or f"https://github.com/{user_login}"
                display = profile_name(entry_profile, user_login)
                user_bio = normalize_whitespace(entry_profile.get("bio"))
                if len(user_bio) > 90:
                    user_bio = user_bio[:89].rstrip() + "…"
                bio_text = f" — {escape_md(user_bio)}" if user_bio else ""
                follower_text = pick(
                    f"{fmt_num(followers_count)} followers",
                    f"关注者 {fmt_num(followers_count)}",
                )
                add(
                    f"  - **[{escape_md(display)} (@{escape_md(user_login)})]({url})** — "
                    f"{follower_text}{bio_text}"
                )
            add_note(
                "Reading note",
                "解读提示",
                "Being followed is not an endorsement; the list is a snapshot of public follows.",
                "关注关系不代表认同或背书；这只是公开关注列表的快照。",
            )
        logins = [str(entry.get("login") or "") for entry in entries if entry.get("login")]
        shown_logins = logins[:60]
        login_text = ", ".join(f"`{escape_md(item)}`" for item in shown_logins)
        if len(logins) > len(shown_logins):
            login_text += pick(
                f" … +{len(logins) - len(shown_logins)} more",
                f" ……另有 {len(logins) - len(shown_logins)} 个",
            )
        bullet("Followed logins", "关注登录名", login_text)
    else:
        add_para(
            "(No followed users, or the following list is not public.)",
            "（没有关注任何用户，或关注列表未公开。）",
        )
    add("")

    # ------------------------------------------------------- recent activity
    if (
        events_requested > 0
        or activity is not None
        or activity_error
        or activity_fetched_at
    ):
        add_h2(
            f"Recent public activity ({len(activity) if activity is not None else 0})",
            f"最近公开动态（{len(activity) if activity is not None else 0}）",
        )
        if activity_error:
            bullet("Activity fetch failed", "动态获取失败", escape_md(activity_error))
        if activity is None:
            if not activity_error:
                add_note(
                    "Legacy checkpoint",
                    "旧断点",
                    "Recent activity was not collected in this snapshot; use `--refresh` to collect it.",
                    "该快照未采集最近公开动态；使用 `--refresh` 重新采集。",
                )
        elif not activity:
            if not activity_error:
                add_para(
                    "No recent public events were returned by the API.",
                    "API 未返回最近公开动态。",
                )
        else:
            if zh_only:
                add("- **最近动态（最多 8 条）**：")
            elif both:
                add("- **Latest events (up to 8) / 最近动态（最多 8 条）**:")
            else:
                add("- **Latest events (up to 8)**:")
            for item in activity[:8]:
                if not isinstance(item, dict):
                    continue
                etype = str(item.get("type") or "Event")
                repo_name = normalize_whitespace(item.get("repo"))
                repo_url = str(item.get("repo_url") or "")
                if repo_name and repo_url:
                    repo_part = f" · [{escape_md(repo_name)}]({repo_url})"
                elif repo_name:
                    repo_part = f" · {escape_md(repo_name)}"
                else:
                    repo_part = ""
                detail = escape_md(event_detail(item, lang))
                add(
                    f"  - {format_date(item.get('created_at'))} · **{escape_md(etype)}**"
                    f"{repo_part} — {detail}"
                )
            if len(activity) > 8:
                add_para(
                    f"… {len(activity) - 8} more events in the full dossier.",
                    f"……另有 {len(activity) - 8} 条动态，见完整档案。",
                )
        if lines and lines[-1] != "":
            add("")

    # ---------------------------------------------------------------- caveats
    add_h2("Caveats", "注意事项")
    add_note(
        "Scope",
        "范围",
        (
            "This brief is a compact index of synthetic demonstration data; consult the full "
            "dossier and JSON for all projects, stars, followed users' repositories, and method notes."
            if synthetic
            else "This brief is a compact index; consult the full dossier and JSON for all projects, "
            "stars, followed users' repositories, and method notes."
        ),
        (
            "本简报只是合成演示数据的紧凑索引；全部项目、Star、关注用户项目与方法说明请见完整档案与 JSON。"
            if synthetic
            else "本简报只是紧凑索引；全部项目、Star、关注用户项目与方法说明请见完整档案与 JSON。"
        ),
    )
    add_note(
        "Do not over-infer",
        "不要过度推断",
        "Public snapshot only. Stars and follows are not measures of quality or personality; do not "
        "infer sensitive personal attributes.",
        "仅基于公开快照。Star 与关注不是质量或人格的度量；不要推断敏感个人属性。",
    )
    add("")
    add("---")
    add("")
    if synthetic:
        if zh_only:
            add(
                "*本简报为虚构演示示例，由合成数据生成，不对应任何真实 GitHub 账号、仓库或个人；"
                "请以完整档案与 JSON 为准。*"
            )
        elif both:
            add(
                "*Fictional demonstration brief generated from synthetic demo data; no real GitHub "
                "account, repository, or person is described; the full dossier and JSON remain "
                "authoritative.*"
            )
            add("")
            add(
                "*中文：本简报为虚构演示示例，由合成数据生成，不对应任何真实 GitHub 账号、仓库或个人；"
                "请以完整档案与 JSON 为准。*"
            )
        else:
            add(
                "*Fictional demonstration brief generated from synthetic demo data; no real GitHub "
                "account, repository, or person is described; the full dossier and JSON remain "
                "authoritative.*"
            )
    elif zh_only:
        add(
            f"*由 github-user-dossier v{__version__} 自动生成；简报由完整档案（{main_ref_zh}）压缩而来，"
            "请以完整档案与 JSON 为准。*"
        )
    elif both:
        add(
            f"*Generated by github-user-dossier v{__version__}; compact digest of the full dossier "
            f"({main_ref}); the full dossier and JSON remain authoritative.*"
        )
        add("")
        add(
            f"*中文：由 github-user-dossier v{__version__} 自动生成；简报由完整档案（{main_ref_zh}）"
            "压缩而来，请以完整档案与 JSON 为准。*"
        )
    else:
        add(
            f"*Generated by github-user-dossier v{__version__}; compact digest of the full dossier "
            f"({main_ref}); the full dossier and JSON remain authoritative.*"
        )
    add("")
    return "\n".join(lines).rstrip() + "\n"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def positive_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a positive number") from exc
    if parsed <= 0 or parsed != parsed:
        raise argparse.ArgumentTypeError("must be a positive number")
    return parsed


def non_negative_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a non-negative number") from exc
    if parsed < 0 or parsed != parsed:
        raise argparse.ArgumentTypeError("must be a non-negative number")
    return parsed


def non_negative_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a non-negative integer") from exc
    if parsed < 0:
        raise argparse.ArgumentTypeError("must be a non-negative integer")
    return parsed


def int_range(low: int, high: int):
    message = f"must be an integer between {low} and {high}"

    def parse_value(value: str) -> int:
        try:
            parsed = int(value)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(message) from exc
        if parsed < low or parsed > high:
            raise argparse.ArgumentTypeError(message)
        return parsed

    return parse_value


def prescan_lang(argv: Sequence[str]) -> str:
    """Detect --lang before argparse so Chinese help works (`--lang zh --help`)."""
    lang = DEFAULT_LANG
    for index, token in enumerate(argv):
        if token == "--lang" and index + 1 < len(argv) and argv[index + 1] in LANG_CHOICES:
            lang = argv[index + 1]
        elif token.startswith("--lang="):
            value = token.split("=", 1)[1]
            if value in LANG_CHOICES:
                lang = value
    return lang


def build_parser(lang: str = DEFAULT_LANG) -> argparse.ArgumentParser:
    zh = ui_lang(lang) == "zh"
    edition = FIXED_LANG
    if edition == "zh":
        prog_name = "gh_user_dossier.zh-CN.py"
    elif edition == "both":
        prog_name = "gh_user_dossier.bilingual.py"
    else:
        prog_name = "gh_user_dossier.py"
    if zh:
        lang_examples = ""
        if edition is None:
            lang_examples = (
                "\n  # 英文为主、中文对照的双语 Markdown（命令行提示仍为英文）\n"
                f"  python3 {prog_name} demo-user --lang both\n"
                "\n  # 纯中文 Markdown 与中文命令行提示\n"
                f"  python3 {prog_name} demo-user --lang zh\n"
            )
        if edition is None:
            language_section = (
                "语言（英文为标准，中文为辅助）：\n"
                "  en    英文（默认）：英文 Markdown 与英文命令行提示\n"
                "  zh    中文（辅助）：中文 Markdown 与中文命令行提示\n"
                "  both  双语 Markdown（英文为主、中文对照）；命令行提示保持英文\n"
                "  提示：`--lang zh --help` 查看本中文帮助；默认帮助为英文。\n"
            )
        else:
            language_section = (
                "版本说明：本脚本是中文版，固定输出中文 Markdown 与中文命令行提示（没有 --lang 参数）。\n"
                "英文版 gh_user_dossier.py 与双语版 gh_user_dossier.bilingual.py 是独立脚本，可在 Releases 分别下载。\n"
            )
        epilog = (
            "示例：\n"
            "  # 一条命令完成采集（优先使用 gh CLI 的登录 token）\n"
            f"  python3 {prog_name} demo-user\n"
            "\n  # 每个关注用户展示最新 5 个公开项目\n"
            f"  python3 {prog_name} demo-user --following-repos 5\n"
            "\n  # 包含最近公开动态（默认 30 条；0 表示关闭）\n"
            f"  python3 {prog_name} demo-user --events 60\n"
            "\n  # 与上一次快照对比，并生成紧凑的 AI 简报\n"
            f"  python3 {prog_name} demo-user --refresh --compare github-user-demo-user.json --brief\n"
            "\n  # 额外导出未裁剪的 GitHub API 原始对象（供其他 AI 分析）\n"
            f"  python3 {prog_name} demo-user --refresh --raw\n"
            "\n  # 干净管道：只把 Markdown 输出到 stdout\n"
            f"  python3 {prog_name} demo-user --stdout --quiet > demo-user.md\n"
            "\n  # 指定输出文件（同目录生成同名 .json）\n"
            f"  python3 {prog_name} demo-user -o dossiers/demo-user.md\n"
            + lang_examples
            + "\n  # 遇到速率限制或中断后，从断点继续\n"
            f"  python3 {prog_name} demo-user --resume\n"
            "\n  # 重新采集并包含 Fork 仓库\n"
            f"  python3 {prog_name} demo-user --refresh --include-forks\n"
            "\n"
            + language_section
            + "\n认证（按优先级）：\n"
            "  1. 环境变量 GITHUB_TOKEN 或 GH_TOKEN\n"
            "  2. 本机 `gh auth token`（已执行 gh auth login；可用 --no-gh-cli 关闭）\n"
            "  3. 匿名请求（60 次/小时；关注用户较多时容易触发限制）\n"
            "\n只采集 GitHub 公开数据；请尊重隐私与适用法律，勿用于骚扰或歧视性分析。\n"
        )
        description = (
            "github-user-dossier v"
            + __version__
            + " — 采集 GitHub 用户的公开资料、自己项目、Star 项目、全部关注用户"
            "及其最新公开项目、最近公开动态，输出便于 AI 分析的 Markdown + JSON；"
            "支持快照对比、紧凑 AI 简报与未裁剪原始 API 数据（--raw）。"
        )
        if edition == "zh":
            description += "中文版：固定中文输出与中文提示（没有 --lang 参数）。"
        else:
            description += "英文为标准，中文为辅助（--lang en|zh|both）。"
    else:
        lang_examples = ""
        if edition is None:
            lang_examples = (
                "\n  # English-first bilingual Markdown (English primary, Chinese secondary)\n"
                f"  python3 {prog_name} demo-user --lang both\n"
                "\n  # Pure Chinese Markdown and Chinese console messages\n"
                f"  python3 {prog_name} demo-user --lang zh\n"
            )
        if edition is None:
            language_section = (
                "Language (English is the standard; Chinese is auxiliary):\n"
                "  en    English (default): English Markdown and English console messages\n"
                "  zh    Chinese (auxiliary): Chinese Markdown and Chinese console messages\n"
                "  both  Bilingual Markdown (English primary, Chinese secondary); console stays English\n"
                "  Tip: `--lang zh --help` shows the Chinese help. The default help is English.\n"
            )
        elif edition == "en":
            language_section = (
                "Edition: English-only (this script is gh_user_dossier.py). It always outputs English "
                "Markdown and English console messages and does not accept --lang. Chinese and bilingual "
                "editions are separate standalone scripts: gh_user_dossier.zh-CN.py and "
                "gh_user_dossier.bilingual.py.\n"
            )
        else:
            language_section = (
                "Edition: bilingual (this script is gh_user_dossier.bilingual.py). It always outputs "
                "English-primary Markdown with Chinese alongside; console messages stay English, and it "
                "does not accept --lang. English-only and Chinese-only editions are separate standalone "
                "scripts: gh_user_dossier.py and gh_user_dossier.zh-CN.py.\n"
            )
        epilog = (
            "Examples:\n"
            "  # One command (uses the gh CLI token when available)\n"
            f"  python3 {prog_name} demo-user\n"
            "\n  # Show the latest 5 public repositories for each followed user\n"
            f"  python3 {prog_name} demo-user --following-repos 5\n"
            "\n  # Include recent public activity (default 30 events; 0 disables it)\n"
            f"  python3 {prog_name} demo-user --events 60\n"
            "\n  # Compare with a previous snapshot and write a compact AI brief\n"
            f"  python3 {prog_name} demo-user --refresh --compare github-user-demo-user.json --brief\n"
            "\n  # Also export untrimmed raw GitHub API objects (for downstream AI analysis)\n"
            f"  python3 {prog_name} demo-user --refresh --raw\n"
            "\n  # Clean pipeline: print only the Markdown to stdout\n"
            f"  python3 {prog_name} demo-user --stdout --quiet > demo-user.md\n"
            "\n  # Write to a chosen path (the sibling .json is generated automatically)\n"
            f"  python3 {prog_name} demo-user -o dossiers/demo-user.md\n"
            + lang_examples
            + "\n  # Resume after a rate limit or interruption\n"
            f"  python3 {prog_name} demo-user --resume\n"
            "\n  # Re-collect from scratch and include forks\n"
            f"  python3 {prog_name} demo-user --refresh --include-forks\n"
            "\n"
            + language_section
            + "\nAuthentication (in order):\n"
            "  1. GITHUB_TOKEN or GH_TOKEN environment variable\n"
            "  2. Local `gh auth token` (after `gh auth login`; disable with --no-gh-cli)\n"
            "  3. Anonymous (60 requests/hour; rate limits are likely with many followed users)\n"
            "\nPublic GitHub data only. Respect privacy and applicable law; do not use for\n"
            "harassment or discriminatory profiling.\n"
        )
        description = (
            "github-user-dossier v"
            + __version__
            + " — collect a GitHub user's public profile, own repositories, starred "
            "repositories, all followed users plus each user's latest public projects, and "
            "recent public activity into AI-friendly Markdown + JSON, with snapshot comparison, "
            "a compact AI brief, and optional untrimmed raw API export (--raw). "
        )
        if edition == "en":
            description += "English-only edition (fixed English output; no --lang option)."
        elif edition == "both":
            description += (
                "Bilingual edition (fixed English-primary + Chinese Markdown; console English; "
                "no --lang option)."
            )
        else:
            description += "English is the standard; Chinese is auxiliary via --lang zh or --lang both."
    parser = argparse.ArgumentParser(
        prog=prog_name,
        description=description,
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    if zh:
        parser.add_argument("username", help="GitHub 用户名、@用户名 或主页 URL")
        output_help = "Markdown 输出路径（需以 .md 结尾；同名 .json 自动生成；默认 github-user-<username>.md）"
        following_help = f"每个关注用户展示的最新公开项目数量（0–100，默认 {DEFAULT_FOLLOWING_REPOS}）"
        repo_sort_help = "“自己的项目”和“关注用户最新项目”的排序字段：pushed=最近推送（默认）、created=最新创建、updated=最近更新"
        desc_help = f"Markdown 中项目简介的最大字符数（0=不截断，默认 {DEFAULT_DESC_CHARS}）"
        lang_help = "输出语言：en=英文（默认）、zh=中文、both=Markdown 英文为主 + 中文对照（命令行提示仍为英文）"
        include_forks_help = "在“自己的项目”和“关注用户最新项目”中包含 Fork 仓库（默认排除；Star 始终完整包含）"
        no_profiles_help = "不逐个获取关注用户的个人资料（只展示登录名和仓库，节省请求次数）"
        resume_help = "从同名 .json 断点继续；不会重复请求已完成的步骤"
        refresh_help = "忽略已有断点，重新采集并覆盖输出"
        no_gh_cli_help = "不尝试从 gh CLI 自动获取 token（仅用环境变量）"
        delay_help = "每次 GitHub API 请求之间的最小间隔秒数（默认 0.1；测试可设 0）"
        timeout_help = "单次 GitHub API 请求超时秒数（默认 20）"
        api_base_help = "GitHub API 基地址（高级 / 测试用，默认 https://api.github.com）"
        events_help = f"最近公开动态数量（0–300，默认 {DEFAULT_EVENTS}；0=不采集本节）"
        compare_help = "与之前的 JSON 快照对比，追加变化章节与 JSON changes；仅展示用途，可与 --resume 同用"
        brief_help = "同时生成紧凑的 AI 简报（<stem>.brief.md，与主文档同目录）"
        raw_help = "同时把未裁剪的 GitHub API 原始对象写入 <stem>.raw.json（供其他 AI 分析；不能从已裁剪断点重建，已有输出请用 --refresh --raw）"
        quiet_help = "抑制 stderr 上的进度/提示信息（错误仍显示）；stdout 的完成摘要不变"
        stdout_help = "将 Markdown 打印到 stdout（不输出完成摘要行；JSON 与简报仍写文件）"
    else:
        parser.add_argument("username", help="GitHub username, @username, or profile URL")
        output_help = "Markdown output path (must end with .md; sibling .json is generated automatically; default: github-user-<username>.md)"
        following_help = f"Number of latest public repositories shown per followed user (0–100, default {DEFAULT_FOLLOWING_REPOS})"
        repo_sort_help = "Sort field for own projects and followed users' latest projects: pushed=last push (default), created=creation date, updated=last update"
        desc_help = f"Maximum description length in Markdown (0 = unlimited, default {DEFAULT_DESC_CHARS}); full descriptions stay in JSON"
        lang_help = "Output language: en=English (default), zh=Chinese, both=English + Chinese Markdown (console stays English)"
        include_forks_help = "Include forks in own projects and followed users' latest projects (excluded by default; starred list always includes all)"
        no_profiles_help = "Do not fetch each followed user's profile (shows login + repos only; saves requests)"
        resume_help = "Resume from the sibling .json checkpoint; completed steps are not requested again"
        refresh_help = "Ignore any existing checkpoint and re-collect from scratch"
        no_gh_cli_help = "Do not try to obtain a token from gh CLI (environment variables only)"
        delay_help = "Minimum seconds between GitHub API requests (default 0.1; set 0 for tests)"
        timeout_help = "Per-request GitHub API timeout in seconds (default 20)"
        api_base_help = "GitHub API base URL (advanced / testing; default https://api.github.com)"
        events_help = f"Recent public events to include (0–300, default {DEFAULT_EVENTS}; 0 disables the section)"
        compare_help = "Compare with an earlier JSON snapshot (adds a Changes section and JSON `changes`); presentation-only, works with --resume"
        brief_help = "Also write a compact AI brief to <stem>.brief.md (sibling of the Markdown file)"
        raw_help = "Also write untrimmed raw GitHub API objects to <stem>.raw.json for downstream AI analysis (requires fresh collection; use --refresh --raw for existing outputs)"
        quiet_help = "Suppress progress/info messages on stderr (errors still shown); the stdout summary is unchanged"
        stdout_help = "Print the Markdown to stdout and suppress completion summary lines (JSON and brief are still written)"

    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help=output_help,
    )
    parser.add_argument(
        "--following-repos",
        type=int_range(0, 100),
        default=DEFAULT_FOLLOWING_REPOS,
        help=following_help,
    )
    parser.add_argument(
        "--events",
        type=int_range(0, MAX_EVENTS),
        default=DEFAULT_EVENTS,
        help=events_help,
    )
    parser.add_argument(
        "--repo-sort",
        choices=("pushed", "created", "updated"),
        default="pushed",
        help=repo_sort_help,
    )
    parser.add_argument(
        "--desc-chars",
        type=non_negative_int,
        default=DEFAULT_DESC_CHARS,
        help=desc_help,
    )
    if edition is None:
        parser.add_argument(
            "--lang",
            choices=LANG_CHOICES,
            default=DEFAULT_LANG,
            help=lang_help,
        )
    else:
        # Fixed-language standalone edition: no --lang option; every output,
        # help text, and console message uses the edition's language.
        parser.set_defaults(lang=edition)
    parser.add_argument(
        "--include-forks",
        action="store_true",
        help=include_forks_help,
    )
    parser.add_argument(
        "--no-following-profiles",
        action="store_true",
        help=no_profiles_help,
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help=resume_help,
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help=refresh_help,
    )
    parser.add_argument(
        "--compare",
        default=None,
        metavar="OLD.json",
        help=compare_help,
    )
    parser.add_argument(
        "--brief",
        action="store_true",
        help=brief_help,
    )
    parser.add_argument(
        "--raw",
        action="store_true",
        help=raw_help,
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help=quiet_help,
    )
    parser.add_argument(
        "--stdout",
        action="store_true",
        help=stdout_help,
    )
    parser.add_argument(
        "--no-gh-cli",
        action="store_true",
        help=no_gh_cli_help,
    )
    parser.add_argument(
        "--request-delay",
        type=non_negative_float,
        default=0.1,
        help=delay_help,
    )
    parser.add_argument(
        "--timeout",
        type=positive_float,
        default=20.0,
        help=timeout_help,
    )
    parser.add_argument(
        "--api-base",
        default=DEFAULT_API_BASE,
        help=api_base_help,
    )
    parser.add_argument("--version", action="version", version=f"github-user-dossier {__version__}")
    return parser


def run(args: argparse.Namespace) -> int:
    lang = args.lang
    ui = ui_lang(lang)
    login = normalize_username(args.username, ui)
    if args.resume and args.refresh:
        raise UsageError(tr(ui, "resume_refresh_conflict"))
    if args.output:
        md_path = Path(args.output).expanduser()
        if md_path.suffix.lower() != ".md":
            raise UsageError(tr(ui, "output_must_md"))
    else:
        md_path = Path(f"github-user-{login}.md")
    md_path = md_path.resolve()
    json_path = md_path.with_suffix(".json")
    brief_path = brief_path_for(md_path)
    raw_path = rawdata_path_for(md_path) if args.raw else None
    quiet = bool(args.quiet)
    stdout_mode = bool(args.stdout)

    options = {
        "following_repos": args.following_repos,
        "repo_sort": args.repo_sort,
        "include_forks": bool(args.include_forks),
        "fetch_following_profiles": not args.no_following_profiles,
        "desc_chars": args.desc_chars,
        "events": args.events,
        "lang": lang,
    }

    compare_data = None
    if args.compare:
        compare_path = Path(args.compare).expanduser().resolve()
        compare_data = load_comparison(compare_path, login, ui)

    resume_data = None
    if args.resume:
        resume_data = load_checkpoint(json_path, login, options, ui)
        if resume_data is None:
            if not quiet:
                print(
                    tr(ui, "resume_missing", path=json_path),
                    file=sys.stderr,
                )
    elif args.refresh and json_path.exists():
        if not quiet:
            print(tr(ui, "refresh_ignored", path=json_path), file=sys.stderr)

    raw: Optional[Dict[str, Any]] = None
    if raw_path is not None:
        if args.resume and resume_data is not None:
            raw = load_rawdata(raw_path, login, options, ui)
            raw["options"] = dict(options)
            gap = raw_coverage_gap(raw, resume_data)
            if gap:
                raise UsageError(
                    tr(ui, "raw_incomplete", path=raw_path, detail=gap)
                )
        else:
            raw = new_rawdata(login, options)

    token, token_source = resolve_token(args.no_gh_cli)
    already_complete = bool(
        resume_data
        and resume_data.get("completed_at")
        and all(entry.get("done") for entry in (resume_data.get("following") or []))
    )
    if not token and not already_complete:
        if not quiet:
            print(tr(ui, "anonymous_hint"), file=sys.stderr)
    elif token and not already_complete:
        if not quiet:
            print(tr(ui, "token_used", source=token_source), file=sys.stderr)

    client = GitHubClient(
        token=token,
        api_base=args.api_base,
        timeout=args.timeout,
        request_delay=args.request_delay,
        lang=lang,
    )

    try:
        if already_complete:
            # A completed checkpoint has nothing left to fetch: re-render only.
            if not quiet:
                print(tr(ui, "already_complete"), file=sys.stderr)
            data = resume_data
        else:
            data = collect_dossier(
                client,
                login,
                options,
                json_path,
                resume_data=resume_data,
                quiet=quiet,
                raw_path=raw_path,
                raw_data=raw,
            )
    except RateLimitError as exc:
        print(tr(ui, "paused", error=exc), file=sys.stderr)
        print(tr(ui, "checkpoint_saved", path=json_path), file=sys.stderr)
        print(
            tr(ui, "resume_hint", login=login, md_path=md_path),
            file=sys.stderr,
        )
        return EXIT_INCOMPLETE
    except AuthError as exc:
        print(tr(ui, "error", error=exc), file=sys.stderr)
        print(tr(ui, "checkpoint_maybe_saved", path=json_path), file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("\n" + tr(ui, "interrupted_saved"), file=sys.stderr)
        print(
            tr(ui, "resume_hint_interrupt", login=login, md_path=md_path),
            file=sys.stderr,
        )
        return 130
    except DossierError as exc:
        print(tr(ui, "error", error=exc), file=sys.stderr)
        if json_path.exists():
            print(tr(ui, "saved_checkpoint_retry", path=json_path), file=sys.stderr)
        return EXIT_ERROR

    data["options"] = options
    summary = compute_summary(data, options)
    data["summary"] = summary
    data["completed_at"] = data.get("completed_at") or utc_now()
    if compare_data is not None:
        data["changes"] = compute_changes(compare_data, data)
    else:
        data.pop("changes", None)

    try:
        atomic_write_json(json_path, data)
        if raw is not None and raw_path is not None:
            finalize_rawdata(
                raw,
                data,
                options,
                related_files={
                    "markdown": md_path.name,
                    "dossier_json": json_path.name,
                    "brief": brief_path.name if args.brief else None,
                },
            )
            save_rawdata(raw_path, raw)
        markdown = render_markdown(data, options)
        atomic_write_text(md_path, markdown)
        if args.brief:
            atomic_write_text(
                brief_path,
                render_brief(data, options, main_name=md_path.name),
            )
        # render_markdown writes the final summary back into data; save again for consistency.
        atomic_write_json(json_path, data)
    except OSError as exc:
        print(tr(ui, "write_failed", error=exc), file=sys.stderr)
        return EXIT_ERROR

    if stdout_mode:
        sys.stdout.write(markdown)
        sys.stdout.flush()
        if args.brief and not quiet:
            print(tr(ui, "brief_written", path=brief_path), file=sys.stderr)
        if args.raw and raw_path is not None and not quiet:
            print(tr(ui, "raw_written", path=raw_path), file=sys.stderr)
    else:
        print(tr(ui, "markdown_generated", path=md_path))
        print(tr(ui, "json_generated", path=json_path))
        if args.brief:
            print(tr(ui, "brief_written", path=brief_path))
        if args.raw and raw_path is not None:
            print(tr(ui, "raw_written", path=raw_path))
        print(
            tr(
                ui,
                "complete_summary",
                login=login,
                own=summary["own_projects_listed"],
                forks=summary["fork_projects_ignored"],
                starred=summary["starred_projects"],
                following=summary["following_users"],
                requests=data["api"].get("requests", 0),
            )
        )
    if summary["following_profiles_failed"] or summary["following_repos_failed"]:
        print(
            tr(
                ui,
                "follow_failures_note",
                profiles=summary["following_profiles_failed"],
                repos=summary["following_repos_failed"],
            ),
            file=sys.stderr,
        )
    return EXIT_OK


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw_argv = list(argv) if argv is not None else list(sys.argv[1:])
    if FIXED_LANG is not None:
        help_lang = FIXED_LANG
    else:
        help_lang = "zh" if prescan_lang(raw_argv) == "zh" else "en"
    parser = build_parser(help_lang)
    args = parser.parse_args(raw_argv)
    if FIXED_LANG is not None:
        args.lang = FIXED_LANG
    ui = ui_lang(args.lang)
    try:
        return run(args)
    except UsageError as exc:
        print(tr(ui, "error", error=exc), file=sys.stderr)
        return EXIT_ERROR
    except DossierError as exc:
        print(tr(ui, "error", error=exc), file=sys.stderr)
        return EXIT_ERROR
    except KeyboardInterrupt:
        print("\n" + tr(ui, "cancelled"), file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
