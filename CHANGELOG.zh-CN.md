# 更新日志

[English (standard)](CHANGELOG.md) | 中文（辅助）

本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)；Markdown/JSON 输出结构带 `schema` 版本号（当前 `github-user-dossier/v1`）。

## [2.2.0] - 2026-12-30

原始 API 导出（rawdata）版本。

### 新增

- **三个版本均新增 `--raw` rawdata 导出**：在 Markdown 旁写入 `<stem>.raw.json`，schema 为 `github-user-dossier-raw/v1`，保留工具实际取回的未裁剪 GitHub REST API 对象：
  - 原始 `profile`；全部原始 `own_repos`（含 Fork）；原始 `starred` `{starred_at, repo}`；原始 `following` 用户对象；
  - 以登录名为键的 `followed_users`：原始资料、最新 N 个原始仓库、单个用户错误与完成状态；
  - 原始 `activity`：完整事件对象与 `payload`（最多 `--events` 条；GitHub 最多提供最近 300 条）；
  - 元数据：`about`、`counts`、`warnings`、`options`、`related_files`、`api`、时间戳与 `*_error` 字段。
- **rawdata 感知的断点与续跑**：rawdata 先于主断点写入，在速率限制/中断时保留；`--resume --raw` 会校验覆盖范围。已完成断点 + 覆盖完整的 rawdata 可**零 API 请求**重新渲染；rawdata 缺失或未覆盖断点时会在任何 API 请求前报错，并提示改用 `--refresh --raw` 或新的输出路径。
- **6 项 rawdata 测试**（共 47 项）：完整未裁剪的资料/仓库/关注/关注用户/事件对象；原始独有字段与完整事件 payload；已完成断点零请求 raw 续跑；限流时保存部分 rawdata 并续跑且不重复已完成步骤；缺失/未覆盖 rawdata 拒绝；禁用采集项警告。
- **文档**：README / README.zh-CN 说明 rawdata 结构、未采集内容、续跑规则与如何交给另一个 AI；PRIVACY 文档补充本地 rawdata 旁路文件说明。

### 变更

- 版本升至 **2.2.0**。标准档案 schema **`github-user-dossier/v1` 不变**：Markdown、标准 JSON、简报与对比格式均未改动，rawdata 绝不嵌入标准 JSON。
- `--raw` 属于输出选项，不写入采集选项；应在重新采集时使用，或在已有且覆盖完整的 rawdata 时配合 `--resume` 使用。
- CI 冒烟检查新增三个版本 `--help` 中的 `--raw`；示例以 v2.2.0 重新生成。测试共 **47 项**。

### 验证

- **47 项离线测试全部通过**；**CI 在 Python 3.9 与 3.12 上通过**。
- **维护者本人账号实测（仅本地验证，不外发）**：v2.2.0 英文版以 `--raw --events 300 --brief` 完成 **139 次 API 请求、0 失败、29 条最近公开动态、615 个 Star、61 个关注用户、177 个关注用户项目**。rawdata（**5.5 MB**）保留 **33 个资料字段（裁剪后 19 个）**、**每个仓库对象 82 个字段（裁剪后 22 个）**、**每个关注用户对象 19 个字段**、**29 条带完整 payload 的事件**；61 个关注用户全部完成，`warnings` 为空。随后对同一已完成断点运行 `--resume --raw --events 300`，不请求 GitHub API，数量与配额信息保持不变。rawdata 与生成文件仅保存在本地。
- **虚构示例**：以 v2.2.0 重新生成并通过 `examples/build_demo.py --check`；不包含真实账号输出或 rawdata。

## [2.1.0] - 2026-12-30

独立语言版本发布。

### 新增

- **仓库根目录提供三个独立的固定语言 CLI 脚本**，并在 Release 中分别下载：
  - `gh_user_dossier.py`：英文版（默认下载）；
  - `gh_user_dossier.zh-CN.py`：中文版（中文 Markdown、简报、命令行提示与 `--help`）；
  - `gh_user_dossier.bilingual.py`：双语版（英文为主、中文对照的 Markdown；命令行提示保持英文）。
  每个都是自包含单文件（仅标准库），固定自己的语言，**不接受 `--lang`**。
- **按版本区分的帮助与描述**：英文版与双语版显示英文帮助；中文版显示中文帮助并说明自己是中文版；各版本帮助都说明其他版本为独立脚本。
- **共享源码 + 生成器**：共享引擎移至 `src/gh_user_dossier.py`；`tools/build_scripts.py` 生成三个根目录脚本并支持 `--check`。CI 校验三者与源码同步并进行语法编译检查。
- **版本测试**（新增 3 项，共 41 项）：验证英文/中文/双语版本默认输出对应语言、显示正确帮助，并拒绝 `--lang`。
- **CI**：校验版本同步、运行 41 项测试、对三个版本做冒烟检查（`--version`、`--help`、拒绝 `--lang`），并在 Python 3.9 与 3.12 上校验虚构示例。

### 变更

- **可下载脚本移除 `--lang`**：需要哪种语言就使用对应脚本；默认文件为英文版 `gh_user_dossier.py`。共享开发引擎 `src/gh_user_dossier.py` 仍支持 `--lang en|zh|both`（仅用于测试与维护）。
- **分开下载**：Release 资产现在分别提供三个脚本，以及按语言区分的虚构示例。上一版 v2.0.1 作为历史版本保留；此前 v1.x/v2.0.0 草稿仍已撤回。
- **文档**：README、PRIVACY、CHANGELOG 已按独立版本更新；示例以 v2.1.0 重新生成；JSON schema 与断点格式不变。
- 版本升至 **2.1.0**。

### 验证

- **41 项离线测试全部通过**；**CI 在 Python 3.9 与 3.12 上通过**。
- **版本同步**：`python3 tools/build_scripts.py --check` 报告三个脚本均是最新；三个根目录脚本均可独立运行并拒绝 `--lang`。
- **维护者本人账号实测（仅本地验证，不外发）**：v2.1.0 英文版实测完成 **139 次 API 请求、0 次失败、28 条最近公开动态**；与上一份快照 `--compare` 报告 **1 个自己项目更新**、**Star +1**，其余数量无变化。中文版与双语版随后对同一已完成断点 `--resume` 重渲染，**零 API 请求**。输出仅保存在本地。
- **虚构示例**：`python3 examples/build_demo.py --check` 通过；不使用任何真实账号数据。
- **发布验收**：全新克隆通过 41 项测试、版本同步检查与虚构示例检查；Release 资产 SHA-256 与仓库文件一致。

### 兼容性说明

- JSON schema 仍为 `github-user-dossier/v1`；断点格式与采集选项不变，任意版本都可续跑已有断点。
- 三个版本固定语言。需要切换输出语言时，用另一个版本脚本、同一个 `-o` 路径加 `--resume`；语言仍是展示层，已完成断点零 API 请求重新渲染。
- 此前 v1.0.0、v1.1.0、v2.0.0 发布物仍已撤回；v2.0.1（单个多语言脚本、虚构示例）作为上一版保留。
- 修改请编辑 `src/gh_user_dossier.py`，再运行 `python3 tools/build_scripts.py`；不要直接编辑生成的根目录脚本。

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

[2.2.0]: https://github.com/yy406907941-bot/github-user-dossier/releases/tag/v2.2.0
[2.1.0]: https://github.com/yy406907941-bot/github-user-dossier/releases/tag/v2.1.0
[2.0.1]: https://github.com/yy406907941-bot/github-user-dossier/releases/tag/v2.0.1
