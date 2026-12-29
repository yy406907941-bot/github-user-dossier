# Changelog

**English (standard)** | [中文（辅助）](CHANGELOG.zh-CN.md)

This project follows [Semantic Versioning](https://semver.org/). The Markdown/JSON output carries a `schema` version (currently `github-user-dossier/v1`).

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

[2.0.1]: https://github.com/yy406907941-bot/github-user-dossier/releases/tag/v2.0.1
