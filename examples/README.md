# Fictional demonstration examples

**Every file in this directory is fictional.** The account "Demo User (@demo-user)", the followed users, repositories, stars, events, dates, and links (`*.example`) are invented to illustrate the output format. They do **not** describe any real GitHub user, and this directory contains no data collected from GitHub.

The files are generated deterministically by [`build_demo.py`](build_demo.py) from a hard-coded synthetic snapshot. The generator makes no network requests and imports only the standard library plus the shared renderer in `src/gh_user_dossier.py`.

## Files

| File | Description |
| --- | --- |
| `demo-user.md` / `.json` / `.brief.md` | English (default) |
| `demo-user.zh-CN.md` / `.zh-CN.json` / `.zh-CN.brief.md` | Chinese edition |
| `demo-user.bilingual.md` / `.bilingual.json` / `.bilingual.brief.md` | English-first bilingual edition |

The synthetic snapshot covers:

- 5 own public repositories (4 shown; 1 fictional fork excluded by default);
- 3 starred repositories, 3 followed users and 9 of their latest projects;
- 6 synthetic recent events (push, release, PR, issue, star, tag);
- a synthetic earlier snapshot used for `--compare`, with 1 added + 1 updated own repository, 1 added star, and 1 added followed user;
- a brief in each language mode.

## Fictional markers

Every generated Markdown file carries a visible banner ("Generated from **synthetic demonstration data** ... not a real GitHub account, repository, or person"), uses `*.example` URLs only, and has a fictional-data footer. Each JSON file includes `"synthetic_example": true`. The CLI never sets that flag in a real collection, so real dossiers do not show these banners.

The optional untrimmed raw sidecar (`--raw`, `<stem>.raw.json`) is **not** included here. Raw exports are local-only outputs and may contain personal data; see [Raw API export](../README.md#raw-api-export).

## Regenerate and verify

```bash
python3 examples/build_demo.py           # regenerate all nine files
python3 examples/build_demo.py --check   # verify files match the generator (used by CI)
```

To create a real dossier (optionally with `--raw` rawdata), run the CLI against a username you are authorised to analyse; see the [README](../README.md). Real outputs, including raw sidecars, should stay local and are not part of this repository.
