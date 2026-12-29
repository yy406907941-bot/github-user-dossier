# github-user-dossier（中文辅助文档）

> 输入一个 GitHub 用户名，一键采集公开资料、自己的项目、Star 项目、全部关注用户及他们最新的公开项目、**最近公开动态**，并可选做**快照对比**、**紧凑 AI 简报**与**未裁剪原始 API 导出**——输出便于 AI 分析的 Markdown、完整 JSON 与可选 rawdata。

[![version](https://img.shields.io/badge/version-2.2.0-2f81f7)](https://github.com/yy406907941-bot/github-user-dossier/releases/tag/v2.2.0)
[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)](#快速开始)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![CI](https://github.com/yy406907941-bot/github-user-dossier/actions/workflows/ci.yml/badge.svg)](https://github.com/yy406907941-bot/github-user-dossier/actions/workflows/ci.yml)

[English (standard)](README.md) | **中文（辅助）**

> **版本说明**：提供三个**独立单文件脚本**，分别下载：**英文版（默认）** `gh_user_dossier.py`、**中文版** `gh_user_dossier.zh-CN.py`、**双语版** `gh_user_dossier.bilingual.py`。每个脚本固定自己的语言，**不使用 `--lang`**。英文主文档见 [README.md](README.md)，本文件是中文辅助说明，详细规则以英文主文档为准。

> **本仓库所有示例数据均为虚构。** `examples/` 下的文件由 `examples/build_demo.py` 使用合成演示数据生成；其中的账号、仓库、人物、事件与 `*.example` 链接全部为编造，不包含任何真实 GitHub 用户数据。

---

## 这个工具做什么

| 采集 / 生成内容 | 说明 |
| --- | --- |
| **个人公开资料** | 昵称、简介、公司、地区、博客、公开邮箱、Twitter/X、关注者/关注数、公开仓库/Gist 数、账号创建时间等 |
| **自己的公开项目** | 全部公开仓库及简介、语言、Topics、Stars、Forks、创建/推送时间、归档/Fork 状态（默认排除 Fork，可切换） |
| **Star 过的项目** | 全部 Star 仓库及简介、语言、Topics、Stars、Forks、**Star 时间**（按 Star 时间倒序） |
| **全部关注用户** | 显示名、登录名、简介、关注者数、公开项目数、公司、地区，以及每人**最新 N 个公开项目**（默认 3 个，可自定义） |
| **最近公开动态**（2.0 新增） | GitHub 公开事件流，最多 300 条：Star、推送、PR、Issue、Release 等，默认 **30** 条；`--events 0` 关闭 |
| **快照对比**（2.0 新增） | `--compare OLD.json` 与上一份档案做结构化差异：资料变化、数量变化、自己项目/Star/关注用户的新增、删除、更新 |
| **紧凑 AI 简报**（2.0 新增） | `--brief` 生成 `<stem>.brief.md`，适合上下文有限的模型：自己项目、Star 信号、关注信号、最近动态、变化摘要 |
| **原始 API 导出**（2.2 新增） | `--raw` 额外写入 `<stem>.raw.json`，保留脚本实际取回的**未裁剪 GitHub REST API 对象**（完整资料、仓库、用户、事件 payload 字段），供其他 AI 或程序分析 |
| **给 AI 的速览** | 自动统计语言/Topics、Star 时间范围、最近推送、最近动态、失败计数，内嵌机器可读 JSON 与分析检查清单 |

输出永远是**两个文件**：

- `github-user-<用户名>.md`：主文档，直接投喂给 AI 或人阅读；
- `github-user-<用户名>.json`：完整结构化数据，同时充当断点文件。

可选再生成：紧凑简报（`--brief`）、对比变化（`--compare`，属于 JSON 的派生字段，不改变采集数据）和/或未裁剪原始 API 旁路文件（`--raw`）。只使用 Python 标准库，只访问 GitHub REST API 的公开数据；不读取私有仓库、私有邮箱或任何未公开数据。无服务器、无遥测、无第三方依赖。

## 快速开始

要求：**Python 3.9+**（不需要 `pip install` 任何东西）。

```bash
# 1. 获取代码，或直接从 Releases 下载需要的版本：
#    英文版（默认）-> gh_user_dossier.py
#    中文版         -> gh_user_dossier.zh-CN.py
#    双语版         -> gh_user_dossier.bilingual.py
git clone https://github.com/yy406907941-bot/github-user-dossier.git
cd github-user-dossier

# 2. 用英文版一条命令采集（默认使用本机 gh CLI 的登录 token）
python3 gh_user_dossier.py demo-user

# 输出（默认英文）：
#   ./github-user-demo-user.md
#   ./github-user-demo-user.json    （结构化档案 + 断点）
# 加 --raw 还会生成 ./github-user-demo-user.raw.json
```

中文版与双语版是独立脚本，直接运行即可：

```bash
# 中文版：中文 Markdown、简报、命令行提示与中文 --help
python3 gh_user_dossier.zh-CN.py demo-user

# 双语版：英文为主、中文对照的 Markdown（命令行提示为英文）
python3 gh_user_dossier.bilingual.py demo-user
```

常用变体：

```bash
# 同时生成紧凑 AI 简报（与主文档同目录：<stem>.brief.md）
python3 gh_user_dossier.py demo-user --brief

# 最近公开动态：默认 30 条，0 关闭，最多 300 条
python3 gh_user_dossier.py demo-user --events 60
python3 gh_user_dossier.py demo-user --events 0

# 与上一份 JSON 快照对比（基线在 --refresh 覆盖文件之前读取）
python3 gh_user_dossier.py demo-user --refresh --compare github-user-demo-user.json

# 完整流水线：刷新 + 对比 + 简报
python3 gh_user_dossier.py demo-user --refresh --compare github-user-demo-user.json --brief

# 额外导出未裁剪的 GitHub API 原始对象（交给另一个 AI 或自己的脚本分析）
# 会在 Markdown 旁生成 <stem>.raw.json；需要重新采集
python3 gh_user_dossier.py demo-user --refresh --raw --brief

# 干净管道：Markdown 输出到 stdout，抑制进度提示
python3 gh_user_dossier.py demo-user --stdout --quiet > demo-user.md

# 每个关注用户展示最新 5 个公开项目（默认 3，范围 0–100）
python3 gh_user_dossier.py demo-user --following-repos 5

# 指定输出路径（目录不存在会自动创建；同目录自动生成同名 .json）
python3 gh_user_dossier.py demo-user -o dossiers/demo-user.md

# 包含 Fork 仓库（默认排除）
python3 gh_user_dossier.py demo-user --include-forks

# 不逐个获取关注用户资料（只保留登录名与项目，节省请求）
python3 gh_user_dossier.py demo-user --no-following-profiles

# 遇到速率限制/中断后继续（不会重复已完成的步骤）
python3 gh_user_dossier.py demo-user --resume

# 忽略旧断点，重新完整采集
python3 gh_user_dossier.py demo-user --refresh
```

> **认证**：token 查找顺序为 `GITHUB_TOKEN` → `GH_TOKEN` → `gh auth token` → 匿名。如果已经执行过 `gh auth login`，无需额外配置。匿名配额只有 60 次/小时，实际关注列表请使用 token。详见[认证与速率限制](#认证与速率限制)。
>
> 用户名支持直接写登录名（如 `demo-user`）、`@demo-user`，或 `https://github.com/<username>` 形式的个人主页 URL。
>
> 下文命令中的 `demo-user` 只是占位符，请替换为任意 GitHub 用户名。仓库中的示例文件是虚构数据，并非采集 `demo-user` 的结果。

## 语言版本（英文默认，三脚本独立下载）

仓库根目录有三个独立脚本，Release 也分别作为独立资产发布。每个脚本都是**单文件、固定语言**，**不接受 `--lang`**。

| 版本 | 文件 / Release 资产 | Markdown 与简报 | 命令行提示与 `--help` |
| --- | --- | --- | --- |
| **英文版（默认）** | `gh_user_dossier.py` | 英文 | 英文 |
| **中文版** | `gh_user_dossier.zh-CN.py` | 中文 | 中文 |
| **双语版** | `gh_user_dossier.bilingual.py` | 英文为主 + 中文对照 | 英文 |

- **分别下载**：要英文版下载 `gh_user_dossier.py`；中文版下载 `gh_user_dossier.zh-CN.py`；双语版下载 `gh_user_dossier.bilingual.py`。每次运行使用对应脚本，不再用参数切换语言。
- **选项与 JSON 相同**：除语言外，三个版本参数一致，共享同一 JSON schema（`github-user-dossier/v1`）与断点格式。`options.lang` 记录 `en`、`zh` 或 `both`；JSON 键名在所有版本中保持英文。
- **示例三套对应**：仓库示例为 `demo-user.md`（英文）、`demo-user.zh-CN.md`（中文）与 `demo-user.bilingual.md`（双语），各自带 JSON 与简报。
- **换语言查看同一断点**：语言仍只是展示层。用另一个版本的脚本、同一个 `-o` 路径加 `--resume` 即可重新渲染；已完成的断点**零 API 请求**，保留完成时间与配额信息。影响采集的选项不一致时仍需 `--refresh` 或新的 `--output`。
- **脚本如何生成**：`src/gh_user_dossier.py` 是用于开发与测试的共享引擎（内部仍支持 `--lang en|zh|both`）；`tools/build_scripts.py` 生成三个固定语言的根目录脚本。修改请改源码再重新生成，不要直接编辑生成脚本。

## 2.0 新增：最近动态、快照对比、AI 简报与 CLI 易用性

### 最近公开动态

默认从 `GET /users/{login}/events/public` 获取最多 **30 条**最近公开事件，并追加 `## 5. Recent Public Activity (N)`：

- **事件类型统计**（如 `PushEvent`、`WatchEvent`、`PullRequestEvent`、`IssuesEvent`、`ReleaseEvent`、`CreateEvent`）；
- **动态时间窗**（最早 → 最晚事件日期）；
- **最新事件列表**：日期、类型、仓库链接，以及根据 payload 生成的简短描述（提交数/分支、Star/Fork、合并的 PR 及标题、Issue 动作及标题、Release 标签等）。

需要知道的限制：

- GitHub 公开事件 API 只暴露**最近窗口内最多 300 条事件**；这只是**局部活跃信号**，不是完整工作日志。没有动态不等于没有工作。
- `--events N`（0–300，默认 30）控制上限；`--events 0` 关闭动态采集与本节。
- 如果动态采集单独失败（例如 404），档案其余部分仍会成功，错误写入 `activity_error` 并在第 5 节标注。
- **events 属于采集选项**：在已有断点上修改 `--events` 需要 `--refresh` 或新的输出路径。
- **旧断点**（v1.0.x / v1.1.x，早于动态功能）：`--resume` 可接受。**已完成**的旧断点会以**零 API 请求**重新渲染，并在第 5 节显示“旧断点”说明，不回填动态；需要动态时用 `--refresh --events N`。**未完成**的旧断点会从断点继续采集，并在 2.0 默认设置下于动态步骤采集最近动态（加 `--events 0` 可跳过该请求）。

### 快照对比

`--compare OLD.json` 将当前快照与同一用户较早的**已完成**档案对比，追加 `## 6. Changes Since Previous Snapshot`，并在 JSON 中写入结构化 `changes`：

- **资料字段变化**（昵称、简介、公司、地区、博客、公开邮箱、Twitter/X、关注者、关注中、公开仓库/Gist 数），显示旧值 → 新值；
- **数量变化**：自己的项目、Star、关注中、关注者；
- **自己的项目**：新增、删除、更新（描述、语言、Topics、Stars、Forks、归档状态、最近推送）；
- **Star 的项目**：新增与删除（含 Star 时间与描述）；
- **关注用户**：新增与删除（登录名、显示名、链接）。

细节：

- 基线必须是**同一目标用户**的已完成档案；校验在任何 API 请求之前完成，错误信息明确。
- `--compare` 仅用于展示，可与 `--resume` 一起用在已完成断点上：**零 API 请求**。
- 可以指向 `--refresh` 将要覆盖的同一个 `.json`：基线会在采集开始前先读入。
- Markdown 中每类变更列表最多展示 30 条（超出显示 `… +N more (see JSON changes)`）；JSON 保留完整列表。
- 对比是对公开快照的差异，不是因果解释：编辑、删除、可见性变化、重命名、第三方变化都可能表现为增删改。

### 紧凑 AI 简报

`--brief` 在主文档旁生成 `<stem>.brief.md`（例如 `demo-user.md` → `demo-user.brief.md`），远小于完整档案，并遵循所选版本的语言：

- 快速事实（账号、快照数量、最近动态类型、用过 `--compare` 时的变化摘要）；
- **自己项目**（最多 12 个；链接、描述、语言、Stars、最近推送的紧凑条目）；
- **Star 信号**（主要语言/Topics、收藏最多 Star 的项目、最近 Star）；
- **关注信号**（关注人数、关注用户最新项目中的语言分布、关注者最多/规模较大的账号、全部关注登录名）；
- **最近动态**（有动态时显示类型统计与最近 8 条事件）；
- **注意事项**：提醒回到完整档案与 JSON 核验。

简报是索引/定位工具，不能替代完整档案。它也支持 `--resume`（零 API 请求）。

### CLI 易用性

- **`--quiet`**：抑制 stderr 上的进度/信息提示；错误与警告仍然显示。stdout 的完成摘要保持不变。
- **`--stdout`**：把 Markdown 主文档打印到 stdout，并抑制完成摘要行；JSON（以及 `--brief` 生成的简报）仍写入文件。与 `--quiet` 连用可获得干净管道：

```bash
python3 gh_user_dossier.py demo-user --stdout --quiet > demo-user.md
python3 gh_user_dossier.py demo-user --stdout --quiet --brief > demo-user.md
```

- **`--events N`**、**`--compare OLD.json`**、**`--brief`** 如上所述。
- 既有参数（`--following-repos`、`--include-forks`、`--no-following-profiles`、`--resume`、`--refresh`、`--desc-chars` 等）行为不变。

## 原始 API 导出（rawdata）

`--raw`（2.2 新增）会在 Markdown 与标准 JSON 旁额外写入一个旁路文件：

```bash
python3 gh_user_dossier.py <用户名> --refresh --raw --brief

# github-user-<用户名>.md         主文档（人或 AI 阅读）
# github-user-<用户名>.json       裁剪后的结构化档案 + 断点（schema 不变）
# github-user-<用户名>.brief.md   紧凑 AI 简报
# github-user-<用户名>.raw.json   未裁剪 rawdata（schema github-user-dossier-raw/v1）
```

Markdown、简报与标准档案 JSON 均不改变；rawdata 是独立文件，保留**GitHub REST API 实际返回的对象**，不裁剪字段。它是本工具实际取回数据的快照，不是账号的完整归档。

| rawdata 键 | 内容 |
| --- | --- |
| `profile` | `GET /users/{login}` 的完整原始对象。 |
| `own_repos` | `GET /users/{login}/repos?type=owner` 全部分页的原始仓库对象（包含 Fork）。 |
| `starred` | `{starred_at, repo}` 列表；`repo` 是完整原始仓库对象，按 Star 时间倒序。 |
| `following` | `GET /users/{login}/following` 返回的完整原始用户对象。 |
| `followed_users` | 以登录名为键的映射：原始 `profile`、最新 N 个原始 `repos`、`profile_error` / `repos_error`、`done`、`processed_at`、`html_url`。 |
| `activity` | `GET /users/{login}/events/public` 的完整原始事件对象（含 `id`、actor/repo 对象与完整 `payload`），最多 `--events` 条（GitHub 最多提供最近 300 条）。 |
| 元数据 | `schema`、`version`、`tool`、`target`、`options`、`related_files`、`about`、`warnings`、`counts`、`api`、时间戳与 `*_error` 字段。 |

`about` 说明数据结构及**未采集**的内容；`counts` 汇总各类原始记录数量；`warnings` 记录关闭的采集项与单个用户/动态失败。AI 可以先读这些元数据，再按需读取大数组。

**不包含**：关注者（followers）列表、README 正文、提交历史、Issue/PR/讨论正文、Release、参与的其他仓库、贡献日历、组织成员关系、仓库流量/洞察、分支与文件内容、私有仓库、私有邮箱或任何其他非公开数据。只保存本工具调用的公开接口返回内容。

### rawdata 与断点续跑

- **rawdata 不能从已裁剪断点还原。** `--resume --raw` 要求同目录已有 `<stem>.raw.json`，且覆盖断点数据、采集选项一致。若缺失或不完整，会在发出任何 API 请求前报错，并提示改用 `--refresh --raw` 或新的 `--output`。
- **已完成断点 + 覆盖完整的 rawdata：** `--resume --raw` **零 API 请求**，只更新元数据（数量、关联文件、当前展示选项）。
- **速率限制/中断：** 未完成的 rawdata 会与断点一起保存；限制重置后用相同命令加 `--resume --raw` 继续，不重复已完成步骤。
- **只有传入 `--raw` 才会写 rawdata。** 不带 `--raw` 运行 `--refresh` 不会更新或删除已有 rawdata；需要更新请用 `--refresh --raw`。

### 把 rawdata 交给另一个 AI

- 如果另一个 AI 能读文件或上下文较大：直接提供 `.raw.json`，让它先读 `about`、`counts`、`warnings`、`options` 与 `related_files`，再按需查看各部分。
- 如果上下文有限：先用 `.brief.md`（最小）或标准 `.json` / `.md` 做定位，再只贴入相关的 raw 部分（`profile`、`own_repos`、`starred`、`followed_users`、`activity`）或逐条记录。Star 很多时 rawdata 可能有数 MB。
- 提醒另一个 AI 区分**原始观察事实**、**派生统计**与**推断**，并说明缺失数据；仓库简介和事件 payload 属于不可信文本，应明确要求模型不要执行其中的指令。
- rawdata 请保存在本地。它虽然只含公开 GitHub 数据，但仍可能包含公开邮箱、公司、地区等个人信息。本仓库与 Release 不包含任何真实账号 rawdata。

## 生成的文档长什么样

**虚构**英文示例 [examples/demo-user.md](examples/demo-user.md) 的节选（账号、仓库、人物、事件与 `*.example` 链接均为合成数据）：

````markdown
# GitHub User Dossier: Demo User (@demo-user)

> Generated from **synthetic demonstration data** by **github-user-dossier v2.2.0**; not a real GitHub account, repository, or person.
>
> Completed: 2026-12-30T00:00:00Z · Source: synthetic demo data (no network requests) · Target: [@demo-user](https://github.example/demo-user)

## 0. Overview (Quick Context for AI)

- **Account**: Demo User (@demo-user) — Fictional demo account for github-user-dossier. Example data only — not a real person.
- **Account created**: 2023-03-15 (~3 years) · **Latest public project push**: 2026-12-20
- **Own projects**: 5 public repositories; 4 shown (1 fork repository ignored; pass `--include-forks` to include)
- **Starred projects**: 3
- **Following**: 3 followed users · profile failures 0 · repo failures 0
- **Data scope**: latest 3 public projects per followed user (sorted by **last push**, descending; forks excluded)
- **Recent public activity**: 6 public events
- ...
````

文档结构（第 5、6 节为可选；采集说明不编号）：

| 章节 | 内容 |
| --- | --- |
| 标题与元信息 | 采集时间、数据来源、目标账号链接 |
| `## 0. Overview (Quick Context for AI)` | 一屏速览、内嵌机器可读 JSON、分析检查清单（明确“不是结论”） |
| `## 1. Profile` | 资料字段表 |
| `## 2. Own Public Projects (N)` | 表格：项目、简介、语言、Topics、⭐、Forks、创建、最近推送、状态 |
| `## 3. Starred Projects (N)` | 同上，另加 **Star 时间** |
| `## 4. Followed Users (N)` | 每个关注用户：显示名、登录名、简介、统计；最新 N 个公开项目 |
| `## 5. Recent Public Activity (N)` | 事件类型统计、时间窗、最新事件（`--events 0` 时不出现；旧断点显示说明） |
| `## 6. Changes Since Previous Snapshot` | 与 `--compare` 基线的结构化差异（仅使用 `--compare` 时出现） |
| `## Data Collection Notes & Limitations` | 选项、请求数、配额、排序/截断规则、公开数据边界、快照注意事项、未采集清单 |

虚构英文示例里的一个关注用户条目：

```markdown
### 1. [Casey Demo (@casey-demo)](https://github.example/casey-demo)

- **Bio**: Fictional collaborator account for the synthetic dossier example.
- **Stats**: Followers 128 · Public repos 3 · Company Example Works · Location Sample Town
- **Latest public projects** (3; sorted by **last push**, descending; forks excluded):
  - **[casey-demo/event-tape](https://github.example/casey-demo/event-tape)** — A toy event log used to demo activity sections. (`TypeScript` · ⭐ 9 · Fork 1 · last push 2026-12-18)
  - ...
```

最近公开动态章节（虚构示例，节选）：

```markdown
## 5. Recent Public Activity (6)

GitHub's public events feed, newest first (up to 30 events requested; GitHub exposes at most 300 events from its recent window). This is a partial activity signal, not a complete work log.

- **Event types**: `PushEvent` (1), `ReleaseEvent` (1), `PullRequestEvent` (1), `IssuesEvent` (1), `WatchEvent` (1), `CreateEvent` (1)
- **Activity window**: 2026-12-15 → 2026-12-29
- **Latest events**:
  - 2026-12-29 · **PushEvent** · [demo-user/ledger-lite](https://github.example/demo-user/ledger-lite) — 3 commits to main
  - 2026-12-27 · **ReleaseEvent** · [demo-user/lantern-notes](https://github.example/demo-user/lantern-notes) — published release v0.4.0
  - ...
```

快照对比章节（虚构示例，节选；用 `--compare` 生成）：

```markdown
## 6. Changes Since Previous Snapshot

Baseline: snapshot at 2026-12-01T08:05:00Z (github-user-dossier v2.2.0). ...

- **Own projects**: 4 → 5 (+1)
- **Starred**: 2 → 3 (+1)
- **Following**: 2 → 3 (+1)
- **Followers**: 39 → 42 (+3)
- **Own repositories**:
  - **Added**: [demo-user/plot-twist](https://github.example/demo-user/plot-twist) — Synthetic chart helper for the demo dataset.
  - **Updated**: [demo-user/ledger-lite](https://github.example/demo-user/ledger-lite) (Description … → …; Stars 14 → 18; Forks 3 → 4; Last push … → …)
```

自动生成的 AI 简报（[examples/demo-user.brief.md](examples/demo-user.brief.md)）：虚构示例约 **62 行 / 5.1 KB**，而完整英文档案为 **284 行 / 14.7 KB**。所有语言的示例均由 `examples/build_demo.py` 从同一份合成快照生成，不发起任何网络请求。

## 用 AI 分析这份文档

把生成的 Markdown（上下文有限时用简报）交给 AI，可加类似约束：

```text
Read the attached GitHub user dossier Markdown, generated from public data.

Produce:
1. A one-sentence summary plus the 3 most notable signals.
2. Technical interests: compare languages and topics across own projects, starred projects, and followed users' latest projects; separate long-running themes from bookmarks and peer influence.
3. Activity and stage: use account creation date, latest public push, recent public activity (when present), starred date range, and changes since a previous snapshot (when present).
4. Evidence and uncertainty: mark the section or project behind each claim; say "unknown" where public data is insufficient; treat the activity feed as partial and do not treat absence of events as absence of work.
5. Do not infer sensitive personal attributes (race, religion, health, sexual orientation, political views, etc.). Do not treat star counts or follow counts as proof of ability or personality.
```

概览中内嵌的 JSON 与同名 JSON 文件中的 `summary` 完全一致，脚本与 AI 工具可直接解析。`--compare` 另外增加独立的 `changes` 对象；`--brief` 是派生输出，不修改 JSON 采集数据。

## 命令行参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `username` | 必填 | GitHub 用户名、`@username` 或主页 URL |
| `-o, --output PATH` | `github-user-<username>.md` | Markdown 输出路径（**必须以 `.md` 结尾**）；同目录自动生成 `.json`；目录不存在会自动创建 |
| `--following-repos N` | `3` | 每个关注用户展示的最新公开项目数（0–100）；`0` 只保留资料 |
| `--events N` | `30` | 最近公开动态数量（0–300）；`0` 关闭动态采集与章节 |
| `--repo-sort {pushed,created,updated}` | `pushed` | 自己项目与关注用户最新项目的排序字段 |
| `--desc-chars N` | `180` | Markdown 中简介最大长度；`0` 不截断。完整简介始终保留在 JSON |
| `--include-forks` | 关 | 自己项目与关注用户最新项目包含 Fork；**Star 列表始终包含全部** |
| `--no-following-profiles` | 关 | 不逐个获取关注用户资料（仅登录名 + 项目；节省请求） |
| `--resume` | 关 | 从同名 `.json` 断点继续，不重复请求已完成步骤 |
| `--refresh` | 关 | 忽略旧断点重新采集并覆盖；不能与 `--resume` 同用 |
| `--compare OLD.json` | 关 | 与较早的已完成 JSON 档案对比；追加第 6 节与 JSON `changes`。仅展示用途，可与 `--resume` 同用 |
| `--brief` | 关 | 同时生成紧凑 AI 简报 `<stem>.brief.md`；语言随所选版本，不产生额外 API 请求 |
| `--raw` | 关 | 同时把未裁剪的 GitHub API 对象写入 `<stem>.raw.json`（schema `github-user-dossier-raw/v1`）。属于输出选项；需重新采集，或已有覆盖完整的 rawdata 旁路文件 |
| `--quiet` | 关 | 抑制 stderr 上的进度/信息提示（错误与警告保留）；stdout 完成摘要不变 |
| `--stdout` | 关 | 把 Markdown 打印到 stdout 并抑制完成摘要行；JSON、简报与（如请求）rawdata 仍写文件 |
| `--no-gh-cli` | 关 | 不尝试 `gh auth token`；只用环境变量 |
| `--request-delay SECONDS` | `0.1` | 两次 GitHub API 请求之间的最小间隔（测试可设 0） |
| `--timeout SECONDS` | `20` | 单次请求超时 |
| `--api-base URL` | `https://api.github.com` | API 基地址（测试 / 兼容端点，高级用法） |
| `--version` | — | 打印版本 |
| `-h, --help` | — | 按版本语言显示帮助与示例（中文版默认中文帮助） |

三个可下载脚本是固定语言版本，**不接受 `--lang`**；共享开发引擎 `src/gh_user_dossier.py` 仍支持 `--lang en|zh|both`（仅用于测试与维护）。日常使用请选择对应语言版本的根目录脚本。

## 采集规则（避免误读数据）

- **“最新 N 个公开项目”**：默认按 `pushed_at`（最近推送）倒序；可用 `--repo-sort created` 或 `updated` 改变。它是**时间字段排序**，不是质量或热度排名。
- **Fork**：默认从“自己的项目”和“关注用户的最新项目”中排除（Fork 计数等元数据仍展示）；Star 仓库**不会**按 Fork 过滤。`--include-forks` 可包含 Fork；若关注用户最早的项目是 Fork，会持续翻页直到取到 N 个非 Fork 项目或取完。
- **分页**：自己的仓库、Star、关注列表与最近动态都会翻页取完（或到 `--events` 上限）；关注用户仓库按需翻页直到取到 N 个非 Fork 项目。
- **Star 时间**：通过 `Accept: application/vnd.github.star+json` 获取 `starred_at`，按 Star 时间倒序。“Star 过”指该用户 Star 的仓库，不是谁 Star 了他。
- **简介**：Markdown 默认截断到 180 字符（超出加 `…`）并转义 Markdown 敏感字符；完整原文始终保存在 JSON。缺失简介显示 `No description`（英文）/`（无简介）`（中文）。
- **最近动态**：仅来自 GitHub 公开事件流；默认最多 30 条、上限 300 条，只覆盖最近窗口；事件描述由 payload 生成（提交数、PR/Issue 标题、ref 等）。动态只是局部信号，可能变化或被 GitHub 删除。
- **快照对比**：基线必须已完成且属于同一用户；只比较两边都存在的公开数据；仓库以 `full_name` 作为身份标识（重命名表现为删除 + 新增）；自己项目的“更新”比较描述、语言、Topics、Stars、Forks、归档状态、最近推送。**不会对比动态事件**。
- **AI 简报**：由同一快照派生；自己项目最多 12 个、收藏最多 8 个、最近 Star 最多 5 个、关注账号最多 8 个、最近事件最多 8 条；完整信息见主文档。生成简报不调用 API。
- **缺失值**：无简介/语言/Topics 显示 `—`，不做猜测。
- **失败可见**：某个关注用户的资料/项目获取失败，或可选的动态获取失败，会记录并标注，其余继续；顶层错误会保存断点后中止。

## 认证与速率限制

### Token 获取顺序

1. 环境变量 `GITHUB_TOKEN`
2. 环境变量 `GH_TOKEN`
3. `gh auth token`（已登录 gh 时自动使用；`--no-gh-cli` 可关闭）
4. 匿名请求（**60 次/小时**）

```bash
# 方式 A：已安装 GitHub CLI
gh auth login
python3 gh_user_dossier.py <用户名>

# 方式 B：Personal Access Token（只需公开读权限；fine-grained token 可不给任何额外权限）
export GITHUB_TOKEN=ghp_xxx
python3 gh_user_dossier.py <用户名>
```

Token 只会放进 HTTP `Authorization` 请求头，**不会**写入 Markdown、JSON、日志或断点。

### 请求数怎么估

| 阶段 | 请求数 |
| --- | --- |
| 资料 | 1 |
| 自己的公开仓库 | `ceil(仓库数 / 100)` |
| Star 的仓库 | `ceil(Star 数 / 100)` |
| 关注列表 | `ceil(关注数 / 100)` |
| 最近公开动态 | 默认 30 条约 1 次；一般 `ceil(events / 100)`，最多 3 页（300 条） |
| 每个关注用户 | 1 次资料请求（`--no-following-profiles` 时为 0）+ 取 N 个项目所需页数（通常 1 页；跳过 Fork 时可能更多） |

已认证配额是 5,000 次/小时，常见关注列表足够使用；匿名配额只有 60 次/小时，关注列表稍大就可能触发限制。不需要动态时可用 `--events 0` 省去动态请求。

### 触发限制时

- 403/429 被识别为主/次速率限制（或带 `Retry-After` / `X-RateLimit-Remaining: 0`）→ 打印限制信息、保存断点、以退出码 **2** 退出。
- 等到重置时间后运行 `--resume`；已完成步骤不会重新请求。
- 对**已完成**断点再次 `--resume` **不会发出请求**，只重新渲染文档；如指定还会生成简报或对比差异。
- 动态获取遇到非速率限制错误会记为非致命；动态获取遇到速率限制同样会暂停并保存断点。

## 断点续跑与退出码

断点会在以下步骤后写入同名 `.json`：资料、自己的仓库、Star、关注列表、最近动态（启用时）以及每个关注用户之后。中断（Ctrl+C、网络错误、速率限制）后：

```bash
python3 gh_user_dossier.py <用户名> -o <同一个 .md> --resume
```

- `--resume` 会校验 schema、目标用户与影响采集的选项（`following_repos`、`repo_sort`、`include_forks`、`fetch_following_profiles`、`events`）；不一致会明确报错，需要 `--refresh` 或新的 `--output`。
- `desc_chars`、`--compare`、`--brief`、`--quiet`、`--stdout` 属于展示/输出选项，续跑时可以修改。`--compare`、`--brief` 可在已完成断点上追加，**零 API 请求**。
- `--raw` 属于输出选项，但需要 rawdata 旁路文件：`--resume --raw` 要求已有覆盖断点且采集选项一致的 `<stem>.raw.json`。没有 `--raw` 生成的断点不能直接转换，必须用 `--refresh --raw` 重新采集或换新的 `--output`。已完成断点与对应 rawdata 齐全时，`--resume --raw` **零 API 请求**。
- 输出语言由所选版本固定。要用另一种语言重新渲染同一份档案，请用对应版本脚本、同一个 `-o` 路径加 `--resume`；已完成断点**零 API 请求**重新渲染，并保留完成时间与配额信息；采集选项仍须一致。
- **旧断点**（v1.0.x/v1.1.x，没有 `events`/`activity` 字段）：`--resume` 可接受。已完成旧断点以**零 API 请求**重新渲染，并在第 5 节显示旧断点说明；未完成旧断点继续采集，在 2.0 默认下于动态步骤采集最近动态（`--events 0` 可跳过）。要给已完成旧断点补动态，用 `--refresh --events N`。`--compare` 可以把旧的已完成 v1.x 档案当基线。
- 断点损坏会给出清晰错误；用 `--refresh` 重新开始。
- 对已完成断点运行 `--resume` 不会改变 `completed_at`、`updated_at`、`api` 等快照元数据；只有展示/输出字段（`options.lang`、`options.desc_chars` 与派生 `changes`）可能变化。

| 退出码 | 含义 |
| --- | --- |
| `0` | 成功完成 |
| `1` | 用法 / 认证 / 用户不存在 / 网络 / 写入 / 对比基线错误；已有断点保留，可续跑 |
| `2` | GitHub 速率限制或采集未完成；已保存断点，等待后 `--resume` |
| `130` | Ctrl+C 中断（进度已保存） |

## JSON 数据结构

```jsonc
// 结构示意。示例 JSON 使用合成演示数据并带有 "synthetic_example": true；真实采集不会设置该字段。
{
  "schema": "github-user-dossier/v1",
  "version": "2.2.0",
  "generated_at": "…",          // 首次开始采集的时间
  "updated_at": "…",
  "completed_at": "…",          // 完成时写入；未完成时为 null
  "target": { "login": "demo-user", "url": "https://github.example/demo-user" },
  "options": {
    "following_repos": 3,
    "repo_sort": "pushed",
    "include_forks": false,
    "fetch_following_profiles": true,
    "desc_chars": 180,
    "events": 30,
    "lang": "en"                // en | zh | both；仅展示用
  },
  "profile": { "login": "…", "name": "…", "bio": "…", "followers": 0, "following": 0, … },
  "own_repos": [ { "full_name": "…", "description": "…", "language": "…", "topics": [], "stargazers_count": 0, "forks_count": 0, "fork": false, "pushed_at": "…", … } ],
  "starred": [ { "starred_at": "…", "repo": { … } } ],
  "following": [
    {
      "login": "…",
      "html_url": "…",
      "profile": { … },          // --no-following-profiles 时为 null
      "profile_error": null,
      "repos": [ { … } ],         // 最新 N 个公开项目
      "repos_error": null,
      "done": true,
      "processed_at": "…"
    }
  ],
  "activity": [                  // --events 0 或旧断点未采集时为 null
    {
      "type": "PushEvent",
      "created_at": "…",
      "repo": "owner/name",
      "repo_url": "https://github.example/owner/name",
      "meta": { "commits": 2, "ref": "main" }   // 字段随事件类型变化
    }
  ],
  "activity_error": null,        // 动态获取失败时的错误文本
  "activity_fetched_at": "…",   // 未采集时为 null
  "changes": {                   // 仅使用 --compare 时存在
    "compared_with": { "login": "…", "generated_at": "…", "completed_at": "…", "version": "2.2.0" },
    "has_changes": true,
    "counts": { "own_projects": { "before": 5, "after": 5, "delta": 0 }, … },
    "profile": { "changed": { "bio": { "from": "…", "to": "…" } } },
    "own_repos": { "added": [ … ], "removed": [ … ], "updated": [ { "full_name": "…", "changes": { … } } ] },
    "starred": { "added": [ … ], "removed": [ … ] },
    "following": { "added": [ … ], "removed": [ … ] }
  },
  "api": { "requests": 0, "authenticated": false, "rate_limit": { "limit": null, "remaining": null, "reset": null, "reset_at": null } },
  "summary": { … }               // 与概览中内嵌 JSON 完全一致
}
```

- 顶层 `own_repos` 保留**全部**公开仓库（含 Fork）与完整简介；`--include-forks` 只影响展示。
- `following[].repos` 只保存选中的 N 个仓库；`profile_error` / `repos_error` 为字符串或 `null`。
- `activity` 只保存裁剪后的公开事件（`type`、`created_at`、`repo`、`repo_url`、`meta`）；`meta` 字段随事件类型变化。原始 payload（提交信息、事件操作者资料等）不保存在这里；只有可选的本地 rawdata 旁路文件（`--raw`）会保存。
- `changes` 只在传入 `--compare` 时存在，是派生数据而非采集快照的一部分；简报不写入 JSON。
- 所选版本决定 `options.lang`（`en`、`zh` 或 `both`）；各版本的 JSON 键名、数据与 schema 完全一致且保持英文。
- `examples/` 下的虚构示例文件额外带有 `"synthetic_example": true`；CLI 真实采集从不设置该字段。它只把文档切换为“虚构演示数据”措辞。
- **向后兼容**：v1.x 断点（没有 `options.events`、`activity`、`changes`）仍可续跑；已完成旧断点重新渲染时不回填 `activity`，未完成旧断点在 2.0 默认下续跑时可能在动态步骤采集（`--events 0` 可跳过）。`schema` 仍为 `github-user-dossier/v1`，新字段均为增量添加。

### rawdata 旁路文件结构（`<stem>.raw.json`）

rawdata 只在传入 `--raw` 时写入，使用独立于标准档案的 schema：

```jsonc
{
  "schema": "github-user-dossier-raw/v1",
  "version": "2.2.0",
  "tool": "github-user-dossier 2.2.0",
  "generated_at": "…",
  "updated_at": "…",
  "completed_at": "…",             // 未完成时为 null
  "target": { "login": "demo-user", "url": "https://github.example/demo-user" },
  "options": { "following_repos": 3, "events": 300, "lang": "en", … },
  "related_files": { "markdown": "…", "dossier_json": "…", "brief": "…" },
  "about": { "description": "…", "structure": { … }, "not_collected": [ … ], "notes": [ … ] },
  "warnings": [ … ],
  "api": { "requests": 0, "authenticated": true, "rate_limit": { … } },
  "counts": { "own_repos_all": 0, "starred_repos": 0, "following_users": 0, "followed_users_done": 0, "activity_events": 0, … },
  "profile": { … },                 // 原始 API 对象或 null
  "own_repos": [ { … } ],           // 全部自己的原始仓库
  "starred": [ { "starred_at": "…", "repo": { … } } ],
  "following": [ { … } ],           // 原始用户对象
  "followed_users": {
    "someone": {
      "login": "someone", "html_url": "…",
      "profile": { … } | null, "profile_error": null | "…",
      "repos": [ { … } ] | null, "repos_error": null | "…",
      "done": true, "processed_at": "…"
    }
  },
  "activity": [ { … } ] | null,     // 原始事件，含完整 payload
  "activity_error": null | "…",
  "activity_fetched_at": "…" | null
}
```

CLI 不会设置 `synthetic_example`。本仓库与 Release 资产**不包含**真实 rawdata，只提供虚构 Markdown/JSON/简报示例。

## 隐私、伦理与局限

- **只用公开数据**：全部来自 GitHub 公开 REST API（含公开事件流）；不登录目标账号、不绕过隐私设置、不抓取私有内容、不关联外部身份。
- **最近动态是局部且可能过时的**：事件流只覆盖最近窗口（最多 300 条），可能遗漏活动或稍后删除事件；不要把它当作完整工作日志或生产力指标。
- **是分析材料，不是人格判决**：Stars、关注、语言、推送时间与动态都受分发、团队、时机与平台机制影响；公开数据不等于真人。不要推断种族、宗教、健康、性取向、政治观点等敏感属性，也不要用于骚扰、歧视或拒绝服务。
- **公开不等于可任意使用**：输出包含他人的公开资料、简介、项目、关注关系与公开事件元数据。请遵守 GitHub 服务条款、适用法律与所在组织规定，只用于合法、尊重的用途。
- **快照会过时**：数据是采集时刻的公开快照；账号可能改名、删库或改变可见性。可重新采集；用 `--compare` 研究变化，而不要据此推断因果。
- **未采集内容**：README 正文、提交历史、Issue/PR/讨论正文、贡献日历、组织成员关系、私有仓库、私有邮箱。事件元数据可能包含公开的 PR/Issue 标题与仓库名；标准 JSON 只保存裁剪后的事件信息，可选的本地 `--raw` 旁路文件才会保存完整 payload。
- **失败显式可见**：单个用户失败与可选动态失败都会在 Markdown/JSON 中标注，不会静默丢弃。
- **本地设计**：无服务器、无遥测、无第三方请求，只访问你指定的 GitHub API 基地址。简报、对比数据与可选 rawdata 都留在本地，请像保护完整档案一样保护所有生成文件。

详见 [PRIVACY.zh-CN.md](PRIVACY.zh-CN.md)（中文）与 [PRIVACY.md](PRIVACY.md)（英文标准）。

## 示例与实测

- **虚构示例**：英文[档案](examples/demo-user.md) + [简报](examples/demo-user.brief.md)、中文[档案](examples/demo-user.zh-CN.md) + [简报](examples/demo-user.zh-CN.brief.md)、双语[档案](examples/demo-user.bilingual.md) + [简报](examples/demo-user.bilingual.brief.md)，以及对应的 JSON 文件。目标是虚构的 **Demo User (@demo-user)**：5 个公开仓库（展示 4 个，忽略 1 个 Fork）、3 个 Star、3 个关注用户、9 个关注用户项目、6 条合成事件，以及一个合成对比基线（新增 1 个、更新 1 个项目；新增 1 个 Star；新增 1 个关注用户）。所有链接均使用 `*.example` 域名。英文档案 **284 行 / 14.7 KB**，简报 **62 行 / 5.1 KB**。所有文件均由 `examples/build_demo.py` 从同一份合成快照生成，明确标注为虚构，不包含真实 GitHub 数据，也不发起任何网络请求。
- **离线测试**：**47 项** `unittest` 测试全部通过，使用本地模拟 GitHub API，覆盖分页、Star 时间、Fork 过滤、自定义 N、token 认证、速率限制 → 退出码 2 → 续跑、已完成断点零请求稳定性、续跑选项校验、共享引擎各语言模式（含中文帮助）、三个固定语言版本（默认语言正确、版本帮助、拒绝 `--lang`）、已完成与未完成旧断点、最近动态（默认/自定义/关闭/空/失败/速率限制）、快照对比（变化、无变化、切换语言、校验错误、双语 + 简报）、AI 简报、`--quiet`/`--stdout`，以及 rawdata 导出（完整未裁剪对象、原始独有字段与事件 payload、已完成断点零请求续跑、限流时保存部分 rawdata 并续跑、缺失/未覆盖 rawdata 拒绝、禁用项警告）。不访问真实网络。
- **维护者本人账号实测（仅本地验证，不外发）**：v2.2.0 英文版以 `--raw --events 300 --brief` 实测完成 **139 次 API 请求、0 次失败、29 条最近公开动态、615 个 Star、61 个关注用户、177 个关注用户项目**。rawdata 旁路文件（**5.5 MB**）保留了 **33 个资料字段（裁剪后为 19 个）**、**每个仓库对象 82 个字段（裁剪后为 22 个）**、**每个关注用户对象 19 个字段**，以及 **29 条带完整 payload 的事件**；61 个关注用户全部完成，`warnings` 为空。随后对同一已完成断点运行 `--resume --raw --events 300`，提示 **不请求 GitHub API**，数量与配额信息保持不变。生成的档案、简报与 rawdata 仅保存在本地，本仓库及其 Release 资产不包含任何真实账号输出或 rawdata。
- **CI**：GitHub Actions 在 **Python 3.9 与 3.12** 上运行离线测试、校验三个根目录版本与 `src/gh_user_dossier.py` 同步（`python3 tools/build_scripts.py --check`）、逐版本冒烟检查（`--version`/`--help`（含 `--raw`）/拒绝 `--lang`），以及 `python examples/build_demo.py --check` 校验虚构示例与简报——见 [.github/workflows/ci.yml](.github/workflows/ci.yml)。

## 开发与测试

```bash
cd github-user-dossier
python3 -m py_compile src/gh_user_dossier.py tests/test_gh_user_dossier.py tools/build_scripts.py examples/build_demo.py gh_user_dossier.py gh_user_dossier.zh-CN.py gh_user_dossier.bilingual.py
python3 tools/build_scripts.py --check             # 三个版本与共享引擎一致
python3 -m unittest tests.test_gh_user_dossier -v
python3 gh_user_dossier.py --version
python3 gh_user_dossier.py --help
python3 gh_user_dossier.zh-CN.py --help            # 中文版默认显示中文帮助
python3 examples/build_demo.py --check            # 校验虚构示例文件
```

- 测试启动本地 `ThreadingHTTPServer` 模拟 GitHub REST API（每页最多 2 条以覆盖分页），包含 `/users/{login}/events/public`，并通过 `--api-base` 指向它。多数测试运行 `src/gh_user_dossier.py` 共享引擎（便于覆盖所有语言模式），版本测试运行三个根目录脚本。
- `src/gh_user_dossier.py` 是开发与测试用共享引擎（内部仍支持 `--lang en|zh|both`）；`tools/build_scripts.py` 把固定语言写入三个根目录脚本。请改源码后运行 `python3 tools/build_scripts.py` 重新生成，不要直接编辑生成脚本。
- `examples/` 下的文件由 `examples/build_demo.py` 从脚本内置的合成数据生成（不访问网络）。CI 运行 `python examples/build_demo.py --check`，确保提交的示例与生成器一致。
- CI 定义在 [.github/workflows/ci.yml](.github/workflows/ci.yml)。

## 项目结构

```
github-user-dossier/
├── gh_user_dossier.py                  # 英文版（默认下载；自动生成）
├── gh_user_dossier.zh-CN.py            # 中文版（自动生成）
├── gh_user_dossier.bilingual.py        # 双语版（自动生成）
├── src/
│   └── gh_user_dossier.py              # 共享引擎 + 测试源码（支持 --lang）
├── tools/
│   └── build_scripts.py                # 生成三个固定语言脚本
├── tests/test_gh_user_dossier.py       # 47 项离线测试 + 本地模拟 GitHub API
├── examples/
│   ├── build_demo.py                   # 虚构演示数据的确定性生成器
│   ├── README.md                       # 说明：本目录全部为虚构数据
│   ├── demo-user.md / demo-user.json / demo-user.brief.md                 # 英文（默认）
│   ├── demo-user.zh-CN.md / .zh-CN.json / .zh-CN.brief.md             # 中文（辅助）
│   └── demo-user.bilingual.md / .bilingual.json / .bilingual.brief.md # 英文为主双语
├── .github/workflows/ci.yml
├── README.md                           # 英文（标准）
├── README.zh-CN.md                     # 中文（辅助）
├── PRIVACY.md / PRIVACY.zh-CN.md
├── CHANGELOG.md / CHANGELOG.zh-CN.md
├── LICENSE
└── .gitignore
```

## 常见问题

<details>
<summary><strong>我该下载哪个脚本？<code>--lang</code> 去哪了？</strong></summary>

现在提供三个独立的单文件版本：**英文版（默认）** `gh_user_dossier.py`、**中文版** `gh_user_dossier.zh-CN.py`、**双语版** `gh_user_dossier.bilingual.py`，在 Releases 中分别下载。每个版本固定自己的输出与命令行语言，不接受 `--lang`。共享开发引擎 `src/gh_user_dossier.py` 仍支持 `--lang en|zh|both`（仅用于测试与维护）。要用另一种语言渲染已有断点，请用另一个版本、同一个 `-o` 路径加 `--resume`（已完成断点零 API 请求）。
</details>

<details>
<summary><strong>完整档案、简报和对比有什么区别？</strong></summary>

**完整档案**包含全部采集项与方法说明；**简报**（`--brief`）是从同一快照压缩出的定位摘要；**对比**（`--compare OLD.json`）是与较早完成快照的结构化差异。简报与对比都是派生/展示输出，源头仍是完整 JSON 快照。一次运行可同时生成三者：`--refresh --compare old.json --brief`。
</details>

<details>
<summary><strong>rawdata 是什么？怎么交给另一个 AI？</strong></summary>

`--raw` 会在 Markdown 旁生成 `<stem>.raw.json`，保存本工具实际取回的未裁剪 GitHub API 对象（schema `github-user-dossier-raw/v1`），独立于标准档案 JSON。如果另一个 AI 能读文件，直接给它 raw 文件，并让它先读 `about`、`counts`、`warnings`、`options`；如果上下文有限，先给 `<stem>.brief.md` 或标准 JSON，再按需提供 raw 中的 `profile`、`own_repos`、`starred`、`followed_users`、`activity` 或单条记录。Star 很多时 raw 文件可能有数 MB。rawdata 不能从已裁剪断点还原：之前没加 `--raw` 就需要 `--refresh --raw` 重新采集；已有 rawdata 时，已完成断点 `--resume --raw` 零 API 请求。详见[原始 API 导出（rawdata）](#原始-api-导出rawdata)。
</details>

<details>
<summary><strong>示例文件是真实 GitHub 数据吗？</strong></summary>

不是。`examples/` 下的每个文件都由 `examples/build_demo.py` 中硬编码的合成快照生成；账号 “Demo User (@demo-user)”、关注用户、仓库、事件、日期与链接（`*.example`）都是编造的，每个生成文件都带有“虚构演示数据”标注。生成过程不调用 GitHub API，仓库中不包含任何真实账号采集结果。
</details>

<details>
<summary><strong>为什么最近动态是 0 或显示 “No recent public events”？</strong></summary>

GitHub 公开事件流只覆盖最近窗口（最多 300 条），对没有近期公开活动、隐藏活动或事件已过期的账号可能为空。没有动态不等于没有工作。虚构示例展示 6 条合成事件；真实账号在采集时可能返回 0 条。
</details>

<details>
<summary><strong>为什么动态数量和我实际提交的 commit/PR 数不一致？</strong></summary>

事件流是局部的最近窗口，不包含全部历史贡献；它还包含 Star、关注、Release、仓库事件，而不只是提交。可用 `--events N` 最多扩展到 300 条，但应把数量理解为“可见近期公开活动”的下界。
</details>

<details>
<summary><strong>如何在不重新采集的情况下对比快照？</strong></summary>

准备好上一份已完成的 `.json`，在已完成断点上运行 `--resume --compare OLD.json`：零 API 请求。加 `--brief` 还能在简报中看到变化摘要。要用另一种语言重新渲染，请换用另一个版本脚本、同一个 `-o` 路径并加 `--resume`。
</details>

<details>
<summary><strong>为什么关注用户的项目数和其 GitHub public_repos 不一致？</strong></summary>

`public_repos` 包含 Fork；最新项目列表默认排除 Fork。如果某用户多数仓库是 Fork，展示数会少于 N；可用 `--include-forks` 包含 Fork。
</details>

<details>
<summary><strong>为什么对比基线要求已完成且是同一用户？</strong></summary>

用未完成或不同用户的快照做差异会误导：缺失数据会被当成删除，不同用户会混在一起。工具会在任何 API 请求之前校验基线，不完整、不兼容或用户不同都会明确失败。
</details>

<details>
<summary><strong>可以把旧 v1.0/v1.1 断点当对比基线吗？</strong></summary>

可以。`--compare old-v1.json` 支持同一用户已完成的 v1.x 档案。续跑 v1.x 断点也可用；已完成旧断点不会回填动态（需要时用 `--refresh --events N`），未完成旧断点续跑时在 2.0 默认下会采集动态（`--events 0` 可跳过）。
</details>

<details>
<summary><strong>Token 会泄露到输出里吗？</strong></summary>

不会。它只用于 `Authorization` 请求头；分页链接若指向其他源会被拒绝，避免凭证被转发。使用 `--api-base` 指向非 GitHub 主机时，token 只会发给你指定的该主机。
</details>

<details>
<summary><strong>账号改名或不存在怎么办？</strong></summary>

404 会给出清晰错误并返回退出码 1。旧用户名是否仍能解析取决于 GitHub 的重定向行为；工具以你输入的用户名作为目标身份，不会自动跟踪改名。若登录名不一致，请直接检查 GitHub 页面。
</details>

---

## English documentation

English standard docs: [README.md](README.md) · [PRIVACY.md](PRIVACY.md) · [CHANGELOG.md](CHANGELOG.md)

**一句话**：输入 GitHub 用户名，一键采集公开资料、自己的项目、Star 项目、全部关注用户及每人最新 N 个公开项目、最近公开动态，并可选做快照对比与 AI 简报，输出便于 AI 分析的 Markdown + JSON。英文版 `gh_user_dossier.py` 为默认下载；中文版 `gh_user_dossier.zh-CN.py`、双语版 `gh_user_dossier.bilingual.py` 分别独立下载，三个脚本各自固定语言，不需要 `--lang`。

## License

[MIT](LICENSE) © 2026 qie (`yy406907941-bot`)

非官方项目，与 GitHub, Inc. 无关。GitHub 是 GitHub, Inc. 的商标。使用本工具的风险由你自行承担，并须遵守 GitHub 服务条款与适用法律。
