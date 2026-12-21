# 更新日志

## 2026-12-21 — 句子级去 AI 味、章节回看与工具脚本（P1/P2）

- `novel-humanizer`：新增「句子级去 AI 味（定位 → 定点改写）」流程——逐句编号、只改命中的句子、不整章重写；规则包默认全部关闭，由作者按需启用。新增 `references/AI味规则包.md` 与脚本 `scan_ai_flavor.py`（4 组 63 条规则：zh-slop-core 25 / zh-fiction 17 / zh-narrative 14 / zh-punctuation 7）。
- 新增 `snapshot_at.py`：章节时点回看与存档（`--chapter N` 回看，`--write` 把角色状态 / 知情边界 / 时间线 / 伏笔 / 欠账存到 `.novel/tracking/snapshots/chNN.md`）；`novel-progress` 与 `novel-writing` 定稿清单已接入。
- `novel-character`：新增「角色改名」保护流程（先统计再问、自动备份、单字名不自动替换、文件名人工确认）；新增 `rename_character.py`。
- `novel-review`：补上起点向 / 番茄向具体硬指标与「发书前敏感自查」；新增 `references/平台审稿与敏感自查.md`。
- 新增 `import_txt.py`（TXT 按章拆分导入，重复导入跳过已有章节，不改 progress.json）与 `export_epub.py`（导出 EPUB 3，含 toc.ncx）。
- `init_workspace.py` 自动复制 5 个新脚本到 `.novel/scripts/`；`scripts/README.md` 同步文档。

---

## 2026-12-20 — 网文实战方法论（P0，纯文档）

参考市场上多款小说写作插件的做法，把「网文实战打法」补进 Skill（不改代码、不动数据格式）：

- `novel-progress`：新增伏笔状态机（planned → planted → progressing → resolved / abandoned）、预期回收章排期与超期预警、活跃伏笔超 15 条清理提醒；新增读者欠账台账（debts），立下「上章欠账未还，不许开新钩子」的铁律。
- `novel-writing` + `novel-logic`：场景微逻辑卡新增「本章写作约束」（目标 / 阻力 / 禁区 / 读者此刻在等什么）与「收在哪里」，退出状态新增「还了什么账 / 新欠什么账」；微逻辑卡必须回答项同步增加禁区、收尾、欠账三条。
- `novel-writing`：新增第三种工作模式 **作者亲笔模式**（`.novel/config.yaml` 设 `writing_mode: author-draft`），AI 只备料、审稿、记账，正文归作者；附 `references/作者亲笔模式.md`。
- 新增五份方法论参考文档：`novel-analyze/references/黄金三章方法论.md`、`novel-outline/references/爽点节奏与卷纲方法论.md`、`novel-logic/references/伏笔纪律与审校清单.md`、`novel-writing/references/悬念与群像技法.md`、`novel-writing/references/作者亲笔模式.md`。
- 明确不引入：三栏写作台 / 面板 / SQLite（与本地 Markdown + Git 定位冲突）、独立 API key 分流、书库语义向量、流式直播。

---

## 2026-12-17 — 发布到 npm

- `ai-fiction-writer@1.3.1` 已发布到 npm Registry，`dist-tags.latest` 指向 1.3.1；可通过 `dsh plugin add ai-fiction-writer` 或 DSH 插件市场安装。
- README 重写：新增「为什么写小说要用它」、角色合演专节、三种安装方式、系统要求、设置卡选项表、常见问题；更新项目结构（加入 `client.js`）与更新日志。

---

## 2026-12-16 — 每场角色数改为自由填写（v1.3.1）

- 设置卡里的「每场最多角色数」由固定 2/3/4 的下拉选项改为数字输入框；用户可以填写任意 ≥1 的整数（默认 4），Host `Config` 去掉 4 的上限，系统提示直接使用填写值。
- 输入非正整数时会提示并恢复上一个有效值；`novel-writing` 的成本提醒同步去掉 2–4 的硬编码。

---

## 2026-12-16 — 角色合演（实验）与设置开关（v1.3.0）

- 新增可选「角色合演」：在 `novel-writing` 的细纲确认之后、正文之前执行。导演＝主智能体；演员＝每场最多 2–4 个在场关键角色的临时子智能体（只看自己的角色卡、当前状态、已知信息与本场 brief；不写整章、不改文件、不看后文）；裁判＝`novel-logic` + `novel-humanizer`/`novel-review`。角色只能提议，不能改大纲、设定、进度或时间线。
- 插件新增 Host `Config` 与插件页设置卡（React 客户端，跟随 DSH 主题与语言）：总开关（默认关闭）、每章开始前先询问、每场最多角色数、只在关键场景使用。总开关关闭时不进入角色合演步骤、不调用角色子智能体，标准写作流程不变。
- 支持每本书覆盖：`.novel/config.yaml` 的 `character_ensemble: false` 可单独关闭本书；`init_workspace.py` 新建项目默认写入 `character_ensemble: true`（仍受插件总开关控制）；旧项目缺省视为跟随总开关。
- 需要 `@deepseek-ai/schemastery`（通过 DSH 共享包层解析）；`package.json` 增加 `dsh.client` / `./client` 导出；版本升到 1.3.0。

---

## 2026-12-16 — 流程优化：阶段导航、上下文包与状态体检

- 常驻创作导航：新书初始化前先确认书名、题材/平台与目标字数；项目阶段记录在 `.novel/config.yaml` 的 `stage`（选题/大纲/设定/开写/精修），每完成一个阶段或一章更新，并在回复末尾提示「当前阶段 / 下一步」。
- 新增 `纯净版skill/scripts/build_context.py`：把当前章细纲、最近章节切片、追踪文件、活跃伏笔与逻辑状态汇总成 `.novel/progress/context/chNN-context.md`；`novel-writing` 第一步优先读上下文包，缺失或存疑再回原始文件。
- 新增 `纯净版skill/scripts/novel_status.py`：只读扫描章节、汉字数、progress.json、钩子、切片与细纲，报告差异与下一步建议；`novel-progress` 先跑它再同步状态。
- 统一字数同步规则：>500 字必须、10–500 字建议、<10 字忽略；<500 字且未涉及关键设定可跳过元数据同步但需记录修改记录（`novel-progress` 的旧阈值已与 `novel-writing` 对齐）。
- `init_workspace.py` 新增 `--platform`、`--chapter-words`、`--stage`，配置写入 `platform`/`stage`/`chapter_words`，并复制 `build_context.py`、`novel_status.py`；版本 1.2.0。

---

## 2026-12-16 — 插件介绍优化

- 重写中英文插件简介与 README 开头，改为以「它能帮你什么 / 适合谁」为主的收益导向介绍，突出写前确认、一致性兜底、本地 Markdown 与 DSH 开箱即用。
- `package.json` 简介同步更新；市场条目的一句话介绍也更新为同样风格。

---

## 2026-12-16 — DSH 使用体验优化

- 插件新增常驻的「小说创作导航」系统提示：小说创作请求先加载对应 `novel-*` 技能；写正文前加载 `novel-writing` 并遵循确认流程，同时加载 `novel-logic`、`novel-progress`，写后按需加载 `novel-humanizer`、`novel-review`。
- 新增 `纯净版skill/scripts/init_workspace.py`：在当前项目创建 `.novel/` 与 `chapters/` 骨架，生成基础配置/进度/追踪文件并复制辅助脚本；只补缺失文件，不覆盖已有内容。系统提示会给出插件内的实际脚本路径。
- 修正 `novel-writing/SKILL.md` 的工作区树：`chapters/` 位于项目根目录，与 `.novel/` 平级（原先误写在 `.novel/` 下）。
- 修正 `novel-progress/SKILL.md`：移除 DSH 中不存在的 `novel: mark-*` 命令，改为说明直接修改 `.novel/progress/progress.json` 的 `status` 字段；并整理工作区树。
- 中英文插件描述不再写死 Python 脚本数量。

---

## 2026-12-15 — DSH 插件包

- 新增 DeepSeek Harness 插件清单与入口：`package.json` 声明 `dsh.bundle`，`cordis.patch.yml` 装配一行 `ai-fiction-writer`，`index.js` 在激活时读取 `纯净版skill/novel-*/SKILL.md`，把 10 个 `novel-*` Skill 注册到宿主技能目录，`resourceBase` 指向各自技能目录。
- 技能正文不改动；仅在技能正文引用 `.novel/scripts/*.py` 时，于加载内容前追加提示，说明插件自带脚本的路径及复制到工作区的方法。
- 新增中英文插件标题与描述（`locale/en.json`、`locale/zh.json`）和插件图标（`icon.svg`），README 增加 DSH 安装说明。
- 插件不新增工具、不发起网络请求、无额外配置或权限；两个 Python 脚本随插件包分发，需要时由技能提示复制到工作区 `.novel/scripts/`。

---

## 2026-10-10 — 新增方法论参考文档

本次更新将近期从 13 部参考小说拆解学习中沉淀的方法论，抽象为通用版本（不含任何具体作品内容），补充进三个 Skill。

### novel-analyze

- 新增 `references/拆文方法论.md`：八维拆解框架（核心设定/大纲结构/世界观/时间设定/人物设计/爽点设计/节奏与钩子/文风句法）、六步拆解流程、横向对比方法、套路提炼方法与套路卡片模板、高频套路速查表、全套通用拆解记录模板。
- 新增 `references/文风学习指南.md`：文风定位四要素与文风档案模板、混合文风公式（骨架+血肉+调味）、写作纪律清单（十条必须做 / 十条不要做）、句法配比与对话标签库、高频表达分类框架、13 项风格自检清单、文风知识库的采样与更新方法。
- `SKILL.md` 追加「参考文档」小节，并在「文风提取」小节末尾加入指引链接。

### novel-character

- 新增 `references/人物设计方法论.md`：人物设计总公式（主角辨识度/配角记忆点/反派立场/关系网张力）、六种主角起点类型与九种金手指类型、配角五型与十种反派类型矩阵、七种关系网结构与九种核心关系类型、七种成长弧光与成长六阶段对照、关系拆解四步法、通用人物卡模板（主角/配角/反派/切入卡）、题材速配决策表、避坑与检查清单。
- `SKILL.md` 追加「参考文档」小节。

### novel-worldbuilding

- 新增 `references/世界地图构建方法.md`：世界地图设计六原则、六步构建流程（核心舞台 → 层级模型 → 层级功能 → 连接方式 → 主线串联 → 终极舞台埋线）、区域六要素与关键地点五功能位、九种地图结构选型表、通用原创世界地图模板、可构建性自检清单。
- `SKILL.md` 追加「参考文档」小节，说明其与既有 L0–L4 迷雾地图体系的分工（参考文档管前期设计骨架，SKILL.md 管写作期解锁维护）。

### 说明

- 所有新增内容均为通用方法论、模板与清单，不含任何具体书名、角色名或情节，符合本仓库「通用抽象版」的定位。
- 既有 Skill 正文未做任何改动，仅追加参考文档指引，向后兼容。

---

## 2026-06-28 — Initial commit

首次发布：十大 Skill 体系（novel-analyze / novel-outline / novel-character / novel-knowledge / novel-worldbuilding / novel-logic / novel-progress / novel-writing / novel-humanizer / novel-review）、PRD、写作工作流与辅助脚本。
