# 更新日志

[English (standard)](CHANGELOG.md) | 中文（辅助）

本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)；Markdown/JSON 输出结构带 `schema` 版本号（当前 `github-user-dossier/v1`）。

## [2.0.1] - 2026-12-30

隐私与数据纠正版本；重新发布仓库后的首个版本。

### 隐私与数据纠正

- **移除仓库中所有真实 GitHub 账号数据**：删除原示例文件，以及 README、PRIVACY、CHANGELOG、CI 中涉及这些账号、仓库、关注者、事件与统计的全部引用。
- **所有示例现为完全虚构数据**：新增 `examples/build_demo.py`，从硬编码的合成快照确定性地生成 9 个文件（英文、中文、双语档案 + JSON + 简报）：虚构的“Demo User (@demo-user)”、虚构的关注用户、仓库、事件与 `*.example` 链接。生成器不访问网络，不包含任何真实账号数据。
- **虚构标注清晰可见**：每份生成的文档都有顶部声明、“合成演示数据”来源行、“未发起网络请求”说明、虚构数据页脚，以及 JSON 中的 `"synthetic_example": true`。该渲染模式仅在该标记存在时启用，真实采集输出不变。
- **干净重新发布**：原仓库（含 Git 历史、标签与 Release）已删除，并以全新历史重新发布。此前草稿与发布物已撤回；本仓库及 Release 资产不包含任何真实账号输出。
- **占位用户名**：CLI 帮助与错误示例改为占位符 `demo-user`，不再使用真实 GitHub 演示账号。
- **PRIVACY** 明确说明 `examples/` 为合成数据，且此前使用真实数据的草稿已撤回。

### 新增

- 完整档案与简报支持 `synthetic_example` 渲染（虚构声明、“合成演示数据”来源、零请求说明、虚构页脚）。
- `examples/build_demo.py` 及确定性 `--check` 模式；CI 用它校验虚构示例是否为最新状态。
- README/PRIVACY 增加“示例不是真实 GitHub 数据”的 FAQ。

### 变更

- 版本升至 **2.0.1**，输出 schema 仍为 `github-user-dossier/v1`。
- 示例文件改名为 `examples/demo-user.*`；示例内容包含合成快照对比基线与合成动态流。
- CI 版本检查更新为 `2.0.1`；CLI 帮助检查改用 `demo-user` 占位符；原先的示例离线重渲染步骤替换为 `python examples/build_demo.py --check`。
- 保留 **38 项离线测试**，仅使用本地模拟数据；CLI 占位字符串改用 `demo-user`。

### 验证

- **38 项离线测试全部通过**（`python3 -m unittest tests.test_gh_user_dossier -v`）；**CI 在 Python 3.9 与 3.12 上通过**。
- `python examples/build_demo.py --check`：9 个虚构示例文件与生成器一致；示例中不出现 `github.com` 链接，只使用保留的 `*.example` 域名。
- **维护者本人账号实测（仅本地验证，不外发）**：v2.0.1 英文模式完成 **139 次 API 请求、0 次失败、29 条最近公开动态**；与上一份快照 `--compare` 报告 **1 个自己项目更新**，数量无变化。生成文件仅保存在本地，不包含在仓库或 Release 资产中。
- **发布验收**：全新克隆通过 38 项测试与 `examples/build_demo.py --check`；全部 Release 资产的 SHA-256 与仓库文件一致。

### 兼容性说明

- 没有 schema 变更；`synthetic_example` 是仅用于示例的增量字段，CLI 真实采集从不设置。
- 除版本号外，真实采集的 CLI 行为不变；真实运行的 JSON 不新增字段。
- 既有 v1.x 断点仍受支持：已完成断点离线重渲染并显示旧动态说明；未完成断点继续采集（动态步骤会采集，除非传入 `--events 0`）。
- 此前的 v1.0.0、v1.1.0、v2.0.0 发布物不属于这个重新发布的仓库。

## [2.0.0] - 2026-12-30

功能版本，与 2.0.1 一起以纠正后的虚构示例重新发布。

### 新增

- **最近公开动态**：`--events N`（0–300，默认 **30**；`0` 关闭采集与章节）：
  - 新增可断点的 `GET /users/{login}/events/public` 步骤，记录 `activity`、`activity_error`、`activity_fetched_at`；
  - 新增 `## 5. Recent Public Activity (N)`：事件类型统计、时间窗、最新事件及本地化描述；
  - 动态获取的单独失败不致命，会在第 5 节与 JSON 中标注；速率限制仍保存断点并以退出码 2 退出；
  - 没有动态字段的 v1.x 已完成断点离线重渲染并显示旧断点说明；未完成旧断点继续采集。
- **快照对比**：`--compare OLD.json`：
  - 在任何 API 请求之前校验可读 JSON、schema、同一目标用户与 `completed_at`；
  - JSON 新增 `changes`，Markdown 新增 `## 6. Changes Since Previous Snapshot`（数量、资料字段、自己项目/Star/关注用户的新增、删除、更新）；
  - Markdown 每类列表最多 30 条，JSON 保留完整列表；可在已完成断点上零请求使用；基线在 `--refresh` 覆盖同一文件之前读入。
- **紧凑 AI 简报**：`--brief` 在 Markdown 旁生成 `<stem>.brief.md`，遵循同一 `--lang` 模式（快速事实、变化摘要、最多 12 个自己项目、Star/关注信号、最近 8 条事件、注意事项）；不产生额外 API 请求，不写入 JSON。
- **CLI 易用性**：`--quiet` 抑制 stderr 上的进度/信息提示，保留错误与警告；`--stdout` 把 Markdown 打印到 stdout 并抑制完成摘要行。`--stdout --quiet` 可直接用于管道。
- **测试**：从 23 项扩展到 38 项离线测试，覆盖动态、对比、简报、quiet/stdout、采集选项校验与旧断点。
- **CI**：版本检查、中英文帮助检查与示例校验，在 Python 3.9 与 3.12 上运行。

### 变更

- 默认运行现在会获取最近动态（最多 100 条为 1 次分页请求）；需要旧请求规模时用 `--events 0`。
- 文档结构：`5. Recent Public Activity` 为可选；`6. Changes Since Previous Snapshot` 为可选；采集说明不编号。
- JSON `options` 新增 `events`；概览新增最近动态行，AI 检查清单为 6 项。
- 新采集写入 `version: "2.0.0"`（现为 `2.0.1`）；重新渲染旧断点时保留原 `version`。

### 兼容性说明

- schema 仍为 `github-user-dossier/v1`；2.0 新增字段均为增量。
- v1.x 断点仍可续跑；已完成断点离线重渲染且不回填动态，未完成断点按 2.0 默认在动态步骤采集（`--events 0` 可跳过）。
- `events` 属于采集选项；在已有断点上修改需要 `--refresh` 或新输出路径。`lang`、`desc_chars`、`--compare`、`--brief`、`--quiet`、`--stdout` 为展示/输出选项，可在续跑时添加或修改。

[2.0.1]: https://github.com/yy406907941-bot/github-user-dossier/releases/tag/v2.0.1
