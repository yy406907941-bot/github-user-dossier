# GitHub 用户画像素材：Demo User（@demo-user）

> 由 **github-user-dossier v2.1.0** 使用**虚构演示数据**生成，仅用于说明输出格式，不对应任何真实 GitHub 账号、仓库或个人。
>
> 采集完成：2026-12-30T00:00:00Z · 数据来源：合成演示数据（无网络请求） · 目标账号：[@demo-user](https://github.example/demo-user)

## 0. 速览（给 AI 的快速上下文）

- **账号**：Demo User（@demo-user）— 自述：Fictional demo account for github-user-dossier. Example data only — not a real person.
- **账号创建**：2023-03-15（约 3 年） · **最近公开项目推送**：2026-12-20
- **自己的项目**：5 个公开仓库，展示 4 个（忽略 1 个 Fork；`--include-forks` 可包含）
- **Star 过的项目**：3 个
- **关注用户**：3 个关注用户 · 资料失败 0 个 · 项目获取失败 0 个
- **数据规模**：每个关注用户展示最近 3 个公开项目（按 **最近推送** 倒序，排除 Fork）
- **最近公开动态**：6 条公开动态
- **主要语言（自己的项目）**：`Python`（1）、`Rust`（1）、`TypeScript`（1）、`HTML`（1）
- **主要语言（Star 项目）**：`Python`（2）、`TypeScript`（1）
- **高频主题（项目 + Star + 关注对象项目）**：`demo`（10）、`python`（3）、`notes`（3）、`accounting`（2）、`cli`（2）、`typescript`（2）、`examples`（2）、`charts`（1）、`archive`（1）、`prototype`（1）、`research`（1）、`events`（1）
- **Star 时间范围**：2026-09-05 → 2026-12-01

**机器可读速览（与同名 JSON 中的 `summary` 一致）**

````json
{
  "login": "demo-user",
  "name": "Demo User",
  "profile_url": "https://github.example/demo-user",
  "bio": "Fictional demo account for github-user-dossier. Example data only — not a real person.",
  "generated_at": "2026-12-30T00:00:00Z",
  "account_created_at": "2023-03-15T09:00:00Z",
  "account_age_days": 1385,
  "public_repos_reported": 5,
  "own_projects_total": 5,
  "own_projects_listed": 4,
  "fork_projects_ignored": 1,
  "starred_projects": 3,
  "following_users": 3,
  "following_reported": 3,
  "following_profiles_failed": 0,
  "following_repos_failed": 0,
  "following_repos_listed": 9,
  "following_repos_per_user": 3,
  "following_repo_sort": "pushed",
  "include_forks": false,
  "top_own_languages": [
    {
      "name": "Python",
      "count": 1
    },
    {
      "name": "Rust",
      "count": 1
    },
    {
      "name": "TypeScript",
      "count": 1
    },
    {
      "name": "HTML",
      "count": 1
    }
  ],
  "top_starred_languages": [
    {
      "name": "Python",
      "count": 2
    },
    {
      "name": "TypeScript",
      "count": 1
    }
  ],
  "top_following_languages": [
    {
      "name": "Python",
      "count": 2
    },
    {
      "name": "TypeScript",
      "count": 1
    },
    {
      "name": "HTML",
      "count": 1
    },
    {
      "name": "Go",
      "count": 1
    },
    {
      "name": "CSS",
      "count": 1
    },
    {
      "name": "JavaScript",
      "count": 1
    }
  ],
  "top_topics": [
    {
      "name": "demo",
      "count": 10
    },
    {
      "name": "python",
      "count": 3
    },
    {
      "name": "notes",
      "count": 3
    },
    {
      "name": "accounting",
      "count": 2
    },
    {
      "name": "cli",
      "count": 2
    },
    {
      "name": "typescript",
      "count": 2
    },
    {
      "name": "examples",
      "count": 2
    },
    {
      "name": "charts",
      "count": 1
    },
    {
      "name": "archive",
      "count": 1
    },
    {
      "name": "prototype",
      "count": 1
    },
    {
      "name": "research",
      "count": 1
    },
    {
      "name": "events",
      "count": 1
    }
  ],
  "latest_own_push_at": "2026-12-20T14:30:00Z",
  "earliest_star_at": "2026-09-05T09:15:00Z",
  "latest_star_at": "2026-12-01T08:30:00Z"
}
````

**给 AI 的分析提示（是检查清单，不是事实结论）**

- **技术兴趣**：对比“自己的项目”与“Star 项目”的语言、Topics，看哪些是长期主线、哪些只是收藏或临时兴趣。
- **关注圈层**：关注用户的最新项目语言 / 主题，能提示其学习对象或社交圈；关注数量本身不等于投入程度。
- **活跃度与阶段**：结合账号创建时间、最近 push、Star 时间范围，判断是早期探索、持续维护还是近期活跃。
- **项目性质**：区分原创与 Fork；Star 数受传播影响大，不能单独代表质量；缺少简介的项目需谨慎解读。
- **不要过度推断**：公开资料不等于真实人格；不要把缺少数据当作负面信号，也不要推断敏感个人属性。
- **最近动态与变化**：公开事件流只是近期、有限的窗口（最多 300 条事件）；没有动态不等于没有工作。判断变化趋势应使用 `--compare` 对比多次快照，而不是依赖单一快照。

## 1. 个人资料

| 字段 | 内容 |
| --- | --- |
| 显示名称 | Demo User |
| 登录名 | [@demo-user](https://github.example/demo-user) |
| 简介 | Fictional demo account for github-user-dossier. Example data only — not a real person. |
| 公司 | Example Works |
| 所在地 | Example City |
| 博客或主页 | https://example.com/demo-user |
| Twitter / X | @demo\_user |
| 公开邮箱 | demo-user@example.com |
| 关注者 | 42 |
| 关注中 | 3 |
| 公开仓库与 Gist | 5 / 1 |
| 账号创建 | 2023-03-15（约 3 年） |
| 资料最近更新 | 2026-12-29 |
| 账号类型 | User |

## 2. 他自己的公开项目（4）

公开仓库共 5 个；下表展示 4 个，按 **最近推送** 倒序。 已忽略 1 个 Fork 仓库（使用 `--include-forks` 可包含）。

| 项目 | 简介 | 语言 | 主题 | ⭐ | Fork | 创建 | 最近推送 | 状态 |
| --- | --- | --- | --- | ---: | ---: | --- | --- | --- |
| [demo-user/ledger-lite](https://github.example/demo-user/ledger-lite) | A tiny double-entry ledger example for learning bookkeeping. | Python | `accounting`, `demo`, `python` | 18 | 4 | 2025-01-10 | 2026-12-20 | — |
| [demo-user/lantern-notes](https://github.example/demo-user/lantern-notes) | A fictional note-taking CLI used to demonstrate Markdown output. | Rust | `cli`, `notes`, `demo` | 12 | 2 | 2025-04-02 | 2026-11-28 | — |
| [demo-user/plot-twist](https://github.example/demo-user/plot-twist) | Synthetic chart helper for the demo dataset. | TypeScript | `charts`, `demo`, `typescript` | 7 | 1 | 2026-02-14 | 2026-10-05 | — |
| [demo-user/old-sketch](https://github.example/demo-user/old-sketch) | An archived prototype kept for historical context. | HTML | `archive`, `prototype` | 2 | 0 | 2024-06-01 | 2025-05-11 | Archived |

## 3. Star 过的项目（3）

按 Star 时间倒序；Star 列表通常反映兴趣、学习资料与工具收藏，不等于本人参与开发。

| 项目 | 简介 | 语言 | 主题 | ⭐ | Fork | 状态 | Star 时间 |
| --- | --- | --- | --- | ---: | ---: | --- | --- |
| [example-labs/mini-ledger](https://github.example/example-labs/mini-ledger) | Reference implementation used in fictional ledger tutorials. | Python | `accounting`, `examples`, `python` | 120 | 14 | — | 2026-12-01 |
| [sample-collective/quiet-cli](https://github.example/sample-collective/quiet-cli) | A fake CLI toolkit for demonstrating starred-project output. | TypeScript | `cli`, `demo`, `typescript` | 64 | 6 | — | 2026-10-18 |
| [demo-foundation/field-notes](https://github.example/demo-foundation/field-notes) | Example research notes used to illustrate topics. | Python | `notes`, `research`, `examples` | 33 | 3 | — | 2026-09-05 |

## 4. 关注的用户（3）

每个关注用户展示最近 3 个公开项目（按 **最近推送** 倒序，排除 Fork）。 资料获取失败 0 个、项目获取失败 0 个；失败项会在下方单独标注。

### 1. [Casey Demo (@casey-demo)](https://github.example/casey-demo)

- **简介**：Fictional collaborator account for the synthetic dossier example.
- **资料**：关注者 128 · 公开项目 3 · 公司 Example Works · 地区 Sample Town
- **最新公开项目**（3 个；按 **最近推送** 倒序，排除 Fork）：
  - **[casey-demo/event-tape](https://github.example/casey-demo/event-tape)** — A toy event log used to demo activity sections.（`TypeScript` · ⭐ 9 · Fork 1 · 最近推送 2026-12-18）
  - **[casey-demo/field-notes](https://github.example/casey-demo/field-notes)** — Synthetic field notes with examples only.（`HTML` · ⭐ 4 · Fork 0 · 最近推送 2026-12-02）
  - **[casey-demo/scratch-pad](https://github.example/casey-demo/scratch-pad)** — （无简介）（`—` · ⭐ 1 · Fork 0 · 最近推送 2026-11-11）

### 2. [Jordan Sample (@jordan-sample)](https://github.example/jordan-sample)

- **简介**：Fictional maintainer of example repositories.
- **资料**：关注者 305 · 公开项目 3 · 公司 Sample Studio · 地区 Demo City
- **最新公开项目**（3 个；按 **最近推送** 倒序，排除 Fork）：
  - **[jordan-sample/puzzle-kit](https://github.example/jordan-sample/puzzle-kit)** — A made-up puzzle toolkit for the demo.（`Python` · ⭐ 21 · Fork 3 · 最近推送 2026-12-15）
  - **[jordan-sample/tiny-parser](https://github.example/jordan-sample/tiny-parser)** — Example parser with a synthetic test fixture.（`Go` · ⭐ 11 · Fork 2 · 最近推送 2026-11-20）
  - **[jordan-sample/docs-theme](https://github.example/jordan-sample/docs-theme)** — Fictional docs theme used for layout examples.（`CSS` · ⭐ 3 · Fork 0 · 最近推送 2026-10-01）

### 3. [Morgan Example (@morgan-example)](https://github.example/morgan-example)

- **简介**：—
- **资料**：关注者 77 · 公开项目 3 · 公司 Sample Studio
- **最新公开项目**（3 个；按 **最近推送** 倒序，排除 Fork）：
  - **[morgan-example/pixel-ledger](https://github.example/morgan-example/pixel-ledger)** — Synthetic canvas ledger demo.（`JavaScript` · ⭐ 6 · Fork 1 · 最近推送 2026-12-09）
  - **[morgan-example/link-check](https://github.example/morgan-example/link-check)** — A pretend link checker for sample content.（`Python` · ⭐ 2 · Fork 0 · 最近推送 2026-09-27）
  - **[morgan-example/site](https://github.example/morgan-example/site)** — （无简介）（`—` · ⭐ 0 · Fork 0 · 最近推送 2026-08-16）


## 5. 最近公开动态（6）

GitHub 公开事件流，按时间倒序（本次请求最多 30 条；GitHub 仅提供最近窗口内最多 300 条公开事件）。这只是局部的活跃信号，不是完整工作日志。

- **事件类型**：`PushEvent`（1）、`ReleaseEvent`（1）、`PullRequestEvent`（1）、`IssuesEvent`（1）、`WatchEvent`（1）、`CreateEvent`（1）
- **时间范围**：2026-12-15 → 2026-12-29
- **最近动态**：
  - 2026-12-29 · **PushEvent** · [demo-user/ledger-lite](https://github.example/demo-user/ledger-lite) — 向 main 推送 3 个提交
  - 2026-12-27 · **ReleaseEvent** · [demo-user/lantern-notes](https://github.example/demo-user/lantern-notes) — 发布 release v0.4.0
  - 2026-12-24 · **PullRequestEvent** · [example-labs/mini-ledger](https://github.example/example-labs/mini-ledger) — 合并 PR #42：Add sample CSV export
  - 2026-12-21 · **IssuesEvent** · [example-labs/mini-ledger](https://github.example/example-labs/mini-ledger) — 打开 issue #17：Clarify example setup
  - 2026-12-18 · **WatchEvent** · [sample-collective/quiet-cli](https://github.example/sample-collective/quiet-cli) — Star 了仓库
  - 2026-12-15 · **CreateEvent** · [demo-user/plot-twist](https://github.example/demo-user/plot-twist) — 创建标签 v0.1.0

## 6. 与上一次快照相比的变化

基线：2026-12-01T08:05:00Z 的快照（github-user-dossier v2.1.0）。仅对比两次快照中都存在的公开数据；差异可能来自新增动态、编辑、删除或可见性变化。

- **自己的项目**：4 → 5 (+1)
- **Star 项目**：2 → 3 (+1)
- **关注中**：2 → 3 (+1)
- **关注者**：39 → 42 (+3)
- **资料变化**：
  - **简介**: Fictional demo account for synthetic examples. → Fictional demo account for github-user-dossier. Example data only — not a real person.
  - **关注者**: 39 → 42
  - **关注中**: 2 → 3
  - **公开仓库**: 4 → 5
- **自己的项目**：
  - **新增**：[demo-user/plot-twist](https://github.example/demo-user/plot-twist) — Synthetic chart helper for the demo dataset.
  - **更新**：[demo-user/ledger-lite](https://github.example/demo-user/ledger-lite) (简介 A tiny double-entry ledger example. → A tiny double-entry ledger example for learning bookkeeping.; Stars 14 → 18; Fork 3 → 4; 最近推送 2026-11-30T16:00:00Z → 2026-12-20T14:30:00Z)
- **Star 项目**：
  - **新增**：[example-labs/mini-ledger](https://github.example/example-labs/mini-ledger) — Reference implementation used in fictional ledger tutorials. (⭐ 2026-12-01)
- **关注用户**：
  - **新增**：[@morgan-example](https://github.example/morgan-example)（Morgan Example）

## 数据采集说明与局限

- **采集完成时间**：2026-12-30T00:00:00Z
- **工具**：github-user-dossier v2.1.0（虚构演示数据（未发起网络请求））
- **采集选项**：`following_repos=3`、`repo_sort=pushed`、`include_forks=false`、`fetch_following_profiles=true`、`desc_chars=180`、`events=30`、`lang=zh`
- **GitHub API 请求**：0 次（虚构演示；未发起任何网络请求）。
- **排序与截断**：自己的项目与关注对象的最新项目按所选字段倒序；Star 项目按 Star 时间倒序；Markdown 中简介最多 180 字符（`0` 表示不截断），完整 `description` 保留在 JSON 中。
- **公开数据边界**：只包含 GitHub 公开资料与公开仓库；不包含私有仓库、私有关注、组织内部信息、邮箱以外的联系方式或任何未公开数据。
- **快照性质**：关注列表、Star 列表、Star 数和项目状态都是采集时刻的公开快照，之后可能变化；账号可能隐藏关注列表或删除仓库，导致实际可见数量与资料页计数不同。
- **未采集内容**：未读取 README 正文、提交历史、Issue / PR / 讨论、贡献日历或组织成员关系；因此不能据此判断代码质量、真实人格或敏感个人属性。

---

*本文档为虚构演示示例，由合成数据生成，不对应任何真实 GitHub 账号、仓库或个人。*
