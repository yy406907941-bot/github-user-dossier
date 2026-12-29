# Changelog

**English (standard)** | [中文（辅助）](CHANGELOG.zh-CN.md)

This project follows [Semantic Versioning](https://semver.org/). The Markdown/JSON output carries a `schema` version (currently `github-user-dossier/v1`).

## [2.2.0] - 2026-12-30

Raw API export release.

### Added

- **`--raw` rawdata export in all three editions.** It writes a sibling `<stem>.raw.json` with schema `github-user-dossier-raw/v1`, preserving the untrimmed GitHub REST API objects the tool fetched:
  - raw `profile`; all raw `own_repos` (forks included); raw `starred` `{starred_at, repo}` wrappers; raw `following` user objects;
  - `followed_users`, keyed by login, with raw profiles, raw latest-N repositories, per-user errors, and done state;
  - raw `activity` with full event objects and `payload` (up to `--events`; GitHub exposes at most 300 recent events);
  - metadata: `about`, `counts`, `warnings`, `options`, `related_files`, `api`, timestamps, and `*_error` fields.
- **Raw-aware checkpoints and resume.** The raw sidecar is written before the main checkpoint, survives rate limits/interruption, and is validated on `--resume --raw`. A completed checkpoint with a covering sidecar re-renders with **zero API requests**. Missing or uncovered raw data fails before any API request and tells you to use `--refresh --raw` (or a new output).
- **Six rawdata tests** (47 total): full untrimmed profile/repo/following/followed-user/event objects; raw-only fields and full event payloads; completed zero-request raw resume; rate-limit partial raw sidecar + resume without duplicating completed steps; missing and uncovered sidecar rejection; disabled-section warnings.
- **Documentation**: README/README.zh-CN explain the raw file layout, what is not collected, resume rules, and how to hand rawdata to another AI. PRIVACY docs cover the added local raw sidecar.

### Changed

- Version bumped to **2.2.0**. The standard dossier schema **`github-user-dossier/v1` is unchanged**: Markdown, standard JSON, brief, and comparison formats are untouched, and raw data is never embedded in the standard JSON.
- `--raw` is an output-only option and is not stored in the fetch options; use it with a fresh collection, or with `--resume` only when the raw sidecar already exists and covers the checkpoint.
- CI smoke tests now verify `--raw` appears in all three editions' help; examples regenerated with v2.2.0. Tests: **47**.

### Verification

- **47 offline tests pass**; **CI passes on Python 3.9 and 3.12**.
- **Maintainer live verification (own account; output not published)**: v2.2.0 English edition with `--raw --events 300 --brief` completed with **139 API requests, 0 failures, 29 recent public events, 615 starred repositories, 61 followed users, and 177 followed-user projects**. The raw sidecar (**5.5 MB**) retained **33 profile keys vs 19 trimmed**, **82 keys per repository object vs 22 trimmed**, **19 keys per following user**, and **29 events with full payloads**; all 61 followed users were done and `warnings` was empty. A second `--resume --raw --events 300` on the completed checkpoint reported no API requests and kept counts/quota unchanged. Raw output stayed local.
- **Fictional examples**: regenerated with v2.2.0 and verified by `examples/build_demo.py --check`; no real-account output or rawdata is shipped.

## [2.1.0] - 2026-12-30

Separate language editions release.

### Added

- **Three standalone, fixed-language CLI scripts** in the repository root, published as separate Release assets:
  - `gh_user_dossier.py` — English-only (default download);
  - `gh_user_dossier.zh-CN.py` — Chinese-only (Chinese Markdown, brief, console, and `--help`);
  - `gh_user_dossier.bilingual.py` — bilingual (English-primary Markdown with Chinese alongside; console stays English).
  Each is a self-contained single file (standard library only), fixes its language, and **does not accept `--lang`**.
- **Edition-aware help and description**: English and bilingual editions show English help; the Chinese edition shows Chinese help and identifies itself as the Chinese edition. Each help text names the other editions as separate scripts.
- **Shared source + generator**: the canonical engine now lives at `src/gh_user_dossier.py`; `tools/build_scripts.py` generates the three root scripts and supports `--check`. CI verifies they are up to date and compiles them.
- **Edition tests** (3 new; 41 total): English/Chinese/bilingual editions produce the expected language by default, show the right help, and reject `--lang`.
- **CI**: checks edition sync, runs 41 tests, smoke-tests all three editions (`--version`, `--help`, `--lang` rejection), and verifies the fictional examples on Python 3.9 and 3.12.

### Changed

- **`--lang` removed from the downloadable scripts.** Use the script for the language you want; English is the default file `gh_user_dossier.py`. The shared development engine at `src/gh_user_dossier.py` still accepts `--lang en|zh|both` for tests and maintainers.
- **Separate downloads**: Release assets now include the three scripts separately, alongside the language-specific fictional examples. The previous v2.0.1 release remains available as a historical release; earlier v1.x/v2.0.0 drafts remain withdrawn.
- **Docs**: README, PRIVACY, and CHANGELOG updated for editions; examples regenerated with v2.1.0; the JSON schema and checkpoint format are unchanged.
- Version bumped to **2.1.0**.

### Verification

- **41 offline tests pass**; **CI passes on Python 3.9 and 3.12**.
- **Edition sync**: `python3 tools/build_scripts.py --check` reports all three scripts up to date; each root script runs standalone and rejects `--lang`.
- **Maintainer live verification (own account; output not published)**: a v2.1.0 English-edition run completed with **139 API requests, 0 failures, and 28 recent public events**; `--compare` against an earlier snapshot reported **1 updated own repository** and **+1 starred**, with other counts unchanged. The Chinese and bilingual editions re-rendered the same completed checkpoint with `--resume` and **zero API requests**. Output stayed local.
- **Fictional examples**: `python3 examples/build_demo.py --check` passes; no real-account data is used.
- **Release verification**: a fresh clone passes the 41 tests, edition-sync check, and fictional-example check; release asset SHA-256 hashes match the repository files.

### Compatibility notes

- JSON schema remains `github-user-dossier/v1`; checkpoint format and fetch options are unchanged. Any edition can resume an existing checkpoint.
- The editions are fixed-language. To switch output language, run another edition with the same `-o` path and `--resume`; language remains presentation-only, and a completed checkpoint re-renders with zero API requests.
- Previous v1.0.0, v1.1.0, and v2.0.0 releases remain withdrawn; v2.0.1 (single multi-language script, synthetic examples) remains available as the previous release.
- Edit `src/gh_user_dossier.py`, then run `python3 tools/build_scripts.py`; do not edit the generated root scripts directly.

## [2.0.1] - 2026-12-30

Privacy and data-correction release; first release of the republished repository.

### Privacy and data correction

- **Removed all real GitHub account data from the repository**: deleted the former example files and every reference to their accounts, repositories, followers, events, and statistics in the README, PRIVACY, CHANGELOG, and CI configuration.
- **All examples are now entirely fictional.** New `examples/build_demo.py` deterministically generates nine files (English, Chinese, bilingual dossiers + JSON + briefs) from a hard-coded synthetic snapshot: the invented "Demo User (@demo-user)", invented followed users, repositories, events, and `*.example` URLs. It makes no network access and contains no real account data.
- **Fictional data is unmistakable**: every generated document has a top banner, a "synthetic demonstration data" provenance line, a "no network requests" note, a fictional-data footer, and `"synthetic_example": true` in JSON. This rendering mode only activates for that flag; real runs are unchanged.
- **Clean re-publication**: the previous repository, including its Git history, tags, and releases, was deleted and re-published with a fresh history. Earlier drafts and releases are withdrawn; no real-account output is part of this repository or its release assets.
- **Placeholder usernames**: CLI help and error examples now use the placeholder `demo-user` instead of a real GitHub demo account.
- **PRIVACY** now states explicitly that `examples/` is synthetic and that earlier real-data drafts were withdrawn.

### Added

- `synthetic_example` rendering support in the full dossier and brief (fictional banner, "synthetic demo data" source, zero-request wording, fictional footer note).
- `examples/build_demo.py` with a deterministic `--check` mode; CI uses it to verify the fictional examples are up to date.
- README/PRIVACY FAQ entries explaining that the examples are not real GitHub data.

### Changed

- Version bumped to **2.0.1**. Output schema remains `github-user-dossier/v1`.
- Examples renamed to `examples/demo-user.*`; demo content now includes a synthetic comparison baseline and synthetic activity feed.
- CI version smoke check updated to `2.0.1`; CLI help checks use the `demo-user` placeholder; the previous example re-render loop was replaced by `python examples/build_demo.py --check`.
- Tests remain **38 offline tests**, using only local mock data; CLI placeholder strings now use `demo-user`.

### Verification

- **38 offline tests pass** (`python3 -m unittest tests.test_gh_user_dossier -v`); **CI passes on Python 3.9 and 3.12**.
- `python examples/build_demo.py --check`: all nine fictional example files match the generator; no `github.com` links appear in the examples; only reserved `*.example` domains are used.
- **Maintainer live verification (own account; output not published)**: a v2.0.1 English run completed with **139 API requests, 0 failures, and 29 recent public events**; `--compare` against an earlier snapshot reported **1 updated own repository** and no count changes. The generated files stayed local and are not included in the repository or release assets.
- **Release verification**: fresh clone passes the 38 tests and `examples/build_demo.py --check`; all release asset SHA-256 hashes match the repository files.

### Compatibility notes

- No schema change; `synthetic_example` is an additive, demo-only field that the CLI never sets for real collections.
- Real-run CLI behavior is unchanged apart from the version string; JSON output gains no fields for real runs.
- Existing v1.x checkpoints remain supported: completed ones re-render offline with a legacy-activity note; incomplete ones continue collecting (activity is fetched at the activity step unless `--events 0` is passed).
- Previous v1.0.0, v1.1.0, and v2.0.0 releases are not part of this republished repository.

## [2.0.0] - 2026-12-30

Feature release, republished with 2.0.1 under the corrected fictional examples.

### Added

- **Recent public activity** via `--events N` (0–300, default **30**; `0` disables collection and the section):
  - a checkpointed `GET /users/{login}/events/public` step recorded as `activity`, `activity_error`, and `activity_fetched_at`;
  - a `## 5. Recent Public Activity (N)` section with event-type counts, activity window, and newest-first events with localized descriptions;
  - isolated activity failures are non-fatal and shown in Section 5 and JSON; rate limits checkpoint and exit 2;
  - completed v1.x checkpoints without activity re-render offline with a legacy note; incomplete legacy checkpoints continue collecting.
- **Snapshot comparison** via `--compare OLD.json`:
  - validates readable JSON, schema, same target, and `completed_at` **before any API request**;
  - new `changes` object in JSON and `## 6. Changes Since Previous Snapshot` in Markdown (counts, profile field changes, added/removed/updated own repos, added/removed stars, added/removed followed users);
  - Markdown caps each list at 30 entries; JSON keeps the full lists; works on completed checkpoints with zero API requests; the baseline is read before `--refresh` overwrites the same file.
- **Compact AI brief** via `--brief`: writes `<stem>.brief.md` next to the Markdown in the same `--lang` mode (quick facts, change summary, up to 12 own projects, starred/following signals, latest 8 events, caveats); no extra API requests; not stored in JSON.
- **CLI ergonomics**: `--quiet` suppresses informational stderr while keeping errors and warnings; `--stdout` prints the Markdown to stdout and suppresses completion-summary lines. `--stdout --quiet` gives a clean pipe.
- **Tests**: expanded from 23 to 38 offline tests covering activity, comparison, brief, quiet/stdout, fetch-option validation, and legacy checkpoints.
- **CI**: version smoke checks, English/Chinese help checks, and example verification on Python 3.9 and 3.12.

### Changed

- A default run now fetches recent activity (one extra page request for up to 100 events); use `--events 0` for the previous request profile.
- Document outline: `5. Recent Public Activity` is optional; `6. Changes Since Previous Snapshot` is optional; collection notes are unnumbered.
- JSON `options` includes `events`; the overview adds a recent-activity row and the AI checklist has six items.
- New runs write `version: "2.0.0"` (now `2.0.1`); re-rendered legacy checkpoints keep their original `version`.

### Compatibility notes

- Schema remains `github-user-dossier/v1`; all fields added in 2.0 are additive.
- v1.x checkpoints remain resumable; completed ones re-render offline without activity backfill, while incomplete ones collect activity under the 2.0 default unless `--events 0` is passed.
- `events` is a fetch option; changing it on an existing checkpoint requires `--refresh` or a new output path. `lang`, `desc_chars`, `--compare`, `--brief`, `--quiet`, and `--stdout` are presentation/output options and may be added or changed on resume.

[2.2.0]: https://github.com/yy406907941-bot/github-user-dossier/releases/tag/v2.2.0
[2.1.0]: https://github.com/yy406907941-bot/github-user-dossier/releases/tag/v2.1.0
[2.0.1]: https://github.com/yy406907941-bot/github-user-dossier/releases/tag/v2.0.1
