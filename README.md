# AI 小说创作助手（ai-fiction-writer）

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![npm version](https://img.shields.io/npm/v/ai-fiction-writer)](https://www.npmjs.com/package/ai-fiction-writer)

> 一套面向长篇网络小说的「人机协作」创作系统：把小说创作从「一次性生成」变成**可管理、可追溯、可质检**的工程流程。现已打包为 DeepSeek Harness 插件，并发布到 npm。

![角色合演：子智能体输出示例](assets/01-subagent-output.png)

`ai-fiction-writer` 是一套本地化、模块化、Skill 化的 AI 小说创作工作流。核心不是让 AI 替你写完一本，而是让 AI 帮你管理素材、执行规范、检查质量；**创意与决策权始终掌握在作者手里**。

## 为什么写小说要用它

写长篇不是「有灵感就行」，它是个工程活。写到中后期，最容易出问题的往往不是文笔，而是三件事：**设定崩了、逻辑断了、角色串味了**。

- **设定崩**：写到第十章，主角前面还是沉稳的程序员，后面突然变成话痨霸总，自己都没发现。
- **逻辑断**：人明明在城东，下一章出现在城西；角色做出了他不该知道的决定。
- **角色串味**：主角讲道理，反派也讲道理，连小孩都讲道理——像是同一个脑子换了几张脸。

这套工具就是冲着这三件事来的。它不替你写，它替你管。

## 它能帮你什么

- **写前先拦住吃书**：动笔前读前情、角色状态、时间线、伏笔和冻结逻辑；先给场景微逻辑卡与细纲，等你确认后再写正文。
- **长篇一致性有文件兜底**：角色卡、关系图谱、世界地图、历法、物价表、知情边界、逻辑矩阵、进度与钩子都落在 `.novel/`，可以用 Git 追踪、回滚和复用。
- **人机分工明确**：AI 负责整理素材、执行规范、检查质量与提出建议；作者保留创意和最终决定权，小改动走轻量修改流程。
- **全链路十个 Skill**：扫榜拆文、卷章大纲、角色、知识库、世界构建、逻辑预防、进度、正文、去 AI 味质检、多视角审稿，按需加载。
- **可选角色合演（实验）**：写正文前让在场关键角色各自由临时子智能体先演一遍——只输出意图、动作、台词和 OOC 提醒，不写整章、不改文件——再由导演统稿、逻辑/审稿做裁判。默认关闭，可在插件设置里打开，并按书单独关闭。
- **在 DSH 里开箱即用**：装好即注册 10 个 Skill；常驻导航替你选技能，`init_workspace.py` 一键建好 `.novel/` 与 `chapters/`；写前用 `build_context.py` 生成上下文包，`novel_status.py` 一行体检。

### 角色合演：让角色先演，再动笔

角色一多，一个 AI 同时写所有人，说话就容易串味。角色合演的做法是：细纲确认之后、正文之前，给在场的关键角色各开一个临时子智能体，让它们各自「演」一遍。

每个演员只拿到自己的角色卡、当前状态、已知信息和本场 brief，只回答一件事：这一场，我会怎么做、怎么说、心里怎么想。最后还会附一行 OOC 提醒——这个角色**不会**怎么说话、**不会**怎么做。

导演（也就是主对话）收齐提案后裁决：哪些留、哪些改、哪些删，再统一文风写成正文。角色只能提议，不能动大纲、设定和文件；偏离大纲的建议会交给你拍板。

![角色合演：导演在演员提案上做取舍](assets/02-director-cut.png)

> 这个功能默认关闭，按场景按需开启。每多一个角色就多一次子智能体调用，写群像、对手戏时用最划算；一个人赶路的戏就关着。

设置卡长这样，总开关、每章先询问、每场最多角色数、只在关键场景，都在这一张里：

![插件页的角色合演（实验）设置卡](assets/03-settings-card.png)

## 适合谁

- 写到中后期开始吃书、角色 OOC、时间线对不上的长篇作者；
- 想把 AI 当成「资料员 + 编辑 + 质检」而不是代笔的作者；
- 希望小说数据留在本地、可以进 Git 管理的人。
- 在 DeepSeek Harness 里写小说，想要一个不用折腾环境、装上就能用的工具的人。

---

## 安装

`ai-fiction-writer` 现在是一个 DeepSeek Harness 插件包，已发布到 npm。安装后会在会话里注册下面 10 个 Skill，直接用中文描述写作需求或点名技能即可，例如「用 novel-outline 帮我排第一卷大纲」。

三种装法，任选其一：

**1. 插件市场（最省事）**

打开 DSH 的 **插件 → 插件市场**，搜 **AI 小说创作助手** 或 `ai-fiction-writer`，点安装。

**2. 按包名安装**

打开 **插件 → 添加插件**，填 `ai-fiction-writer`（npm 包名）或 `Wooooooooood/ai-fiction-writer`（GitHub 仓库）。

**3. 命令行**

```bash
dsh plugin --profile <你的 profile> add ai-fiction-writer
```

插件本身注册 Skill、提供一段常驻的创作导航提示和一个「角色合演（实验）」设置卡（默认关闭），并附送一组可选 Python 脚本（`init_workspace.py`、`build_context.py`、`novel_status.py`、`generate_logic_matrix.py`、`generate_map.py`、`scan_ai_flavor.py`、`snapshot_at.py`、`rename_character.py`、`import_txt.py`、`export_epub.py`），不新增工具、不发起网络请求、不额外申请权限；创作数据仍全部保存在你工作区的 `.novel/` 目录里。技能正文里用到的 `.novel/scripts/*.py` 若工作区还没有，按技能加载时给出的提示，把插件自带的脚本复制过去即可。

### 系统要求

- DeepSeek Harness `^0.3.0-rc.2` 或更高
- Node.js `>= 18`
- Python `>= 3.8`（可选，仅运行辅助脚本时需要）

### 不用 DSH 也行

这套 Skill 和脚本是通用的，不绑定 DSH。你可以把 `纯净版skill/` 下的内容拷到 VS Code + Cline、Claude Code 或任何支持 Skill 的 AI 工具里，手动复制提示词和流程也能跑通，只是少了插件市场的自动注册和设置卡。

### 在 DSH 里开始

在一个项目目录里开个会话，直接说「帮我开一本新书」即可：AI 会先问 3–4 个简短问题（书名、题材/平台、总字数与单章目标字数，也可以说「直接开始」用默认值），然后用初始化脚本建好工作区（只补缺失文件，不会覆盖已有内容），并把阶段写进 `.novel/config.yaml`。也可以手动初始化：

```bash
python3 纯净版skill/scripts/init_workspace.py --title "书名" --genre "都市穿越"
```

初始化会创建 `.novel/`（配置、大纲、角色、知识库、世界观、逻辑、进度与追踪）和 `chapters/`。之后 AI 会在回复末尾提示「当前阶段 / 下一步」；写前可用 `python3 .novel/scripts/build_context.py` 生成前情上下文包，随时用 `python3 .novel/scripts/novel_status.py` 查看状态与缺失项。写正文前 AI 会先给出场景微逻辑卡和细纲，等你确认后再动笔。

### 角色合演（实验，默认关闭）

1. 打开 **插件 → AI 小说创作助手**，在页面里的「角色合演（实验）」设置卡打开总开关（默认关闭）。
2. 写正文时，在你确认细纲之后、AI 落笔之前，导演（主对话）会按需让在场关键角色各自以临时子智能体“演”一遍（数量在设置卡里自行填写，默认 4 个）：演员只拿到自己的角色卡、当前状态、已知信息和本场 brief，只输出意图/动作/台词/情绪/越界提醒，不写整章、不改文件、不看后文。
3. 导演收集后裁决、统一文风并写最终正文；`novel-logic` 与 `novel-humanizer`/`novel-review` 继续做裁判。角色只能提议，不能改大纲、设定或主线；偏离大纲的建议会交你拍板。
4. 关闭总开关时，不进入角色合演流程，也不会创建角色子智能体；标准写作步骤不变。不需要额外开启 Agent Teams。总开关开启后，每本小说默认使用；在 `.novel/config.yaml` 里设 `character_ensemble: false` 可单独关闭本书。

设置卡里的四个选项：

| 选项 | 默认 | 作用 |
|------|------|------|
| 启用角色合演 | 关 | 总开关。关着时不会创建角色子智能体，写作流程与原来完全一致 |
| 每章开始前先询问 | 关 | 开了之后，每章第一次使用前会先问你一句 |
| 每场最多角色数 | 4 | 自己填，任意 ≥1 的整数，不是写死的 |
| 只在关键场景使用 | 开 | 只在群像、冲突、对话等关键场景启用，单人推进的段落跳过 |

---

## 十大 Skill

| Skill | 名称 | 解决什么问题 | 关键输出 |
|-------|------|------------|---------|
| `novel-analyze` | 扫榜与拆文 | 不知道写什么、不会设计爽点 | 市场趋势报告、对标书拆文、模块库 |
| `novel-outline` | 大纲编排 | 结构松散、节奏失控 | 卷章大纲、细纲、爽点与钩子规划 |
| `novel-character` | 角色档案 | 角色 OOC、关系混乱 | 角色卡、关系图谱、角色弧线 |
| `novel-knowledge` | 知识库管理 | 时代背景错漏、物价/品牌穿帮 | 时间线、物价表、品牌对照、参考文献 |
| `novel-worldbuilding` | 世界构建 | 世界观崩坏、地图矛盾、设定吃书 | 世界总览、动态迷雾地图、历法、势力、规则体系 |
| `novel-logic` | 逻辑预防 | 前后文不一致、细节逻辑漏洞 | 微逻辑卡、动作前四问、知情边界、逻辑矩阵、冻结状态 |
| `novel-progress` | 进度管理 | 写到哪忘了、伏笔丢了 | 章节树、字数统计、状态流转、写作日历 |
| `novel-writing` | 写作核心 | AI 写出来的东西和前文不接 | 上下文注入模板、段落级硬阻塞、修改模式 |
| `novel-humanizer` | 去 AI 味质检 | 文字机械、情感直给、时代错位 | 9 维度评分报告、质量趋势追踪 |
| `novel-review` | 多视角审稿 | 不知道改哪里、找不到毒点 | 编辑/读者/平台/作者四维审稿报告 |

---

## 从源码使用

想改源码、或者不想用 DSH 的，可以克隆仓库：

```bash
git clone https://github.com/Wooooooooood/ai-fiction-writer.git
cd ai-fiction-writer
```

然后按需查阅：

- `纯净版skill/PRD.md` —— 产品需求与架构设计
- `纯净版skill/写作工作流.md` —— 完整工作流与命令清单
- `纯净版skill/novel-writing/SKILL.md` —— 写作核心流程
- `纯净版skill/novel-logic/SKILL.md` —— 逻辑预防
- `纯净版skill/novel-worldbuilding/SKILL.md` —— 世界构建
- `纯净版skill/scripts/` —— 辅助脚本（`init_workspace.py`、`build_context.py`、`novel_status.py`、`generate_logic_matrix.py`、`generate_map.py`、`scan_ai_flavor.py`、`snapshot_at.py`、`rename_character.py`、`import_txt.py`、`export_epub.py`）

---

## 核心原则

1. **零服务端**：所有创作数据以本地文件形式存在，100% 可 Git 追踪。
2. **文件即数据**：Markdown 供人编辑，HTML/JSON 供 AI 消费，双备份自动同步。
3. **Skill 化拆解**：每个 Skill 独立、可组合、可按需调用。
4. **人主导 + AI 辅助**：AI 负责执行、检查、建议；作者保留最终决策权。
5. **修改模式优先**：小改动（<500 字）可跳过完整流程，避免消耗过多 token。
6. **不只看流程，也讲打法**：内置黄金三章、爽点节奏、伏笔纪律、悬念与群像等网文实战方法论，作为参考文档按需查阅。
7. **作者可以选择不代笔**：`.novel/config.yaml` 设 `writing_mode: author-draft`，AI 只备料、审稿、记账，正文一个字都不碰。

### 网文实战机制

除了管住设定和逻辑，工具还管「追读力」：

- **伏笔状态机**：planned → planted → progressing → resolved / abandoned，埋设时就要填预期回收章，超期会预警；活跃伏笔超过 15 条提醒清理。
- **读者欠账台账**：每章向读者许下的承诺都记一笔；上章欠账没还，不许开新钩子。
- **微逻辑卡加两栏**：动笔前先划「禁区」（本章不能写什么）和「收在哪里」（最后一幕落在哪），避免写着写着跑偏。
- **句子级去 AI 味**（默认关闭）：规则包逐句定位命中句，只改作者确认的那几句，不整章重写。
- **章节时点回看**：每章收尾存一份快照（`snapshot_at.py --write`），以后可拨回第 N 章看当时的人物状态、知情边界、伏笔与欠账。

配套脚本：`scan_ai_flavor.py`（句子级扫描）、`snapshot_at.py`（章节快照）、`rename_character.py`（改名保护）、`import_txt.py`（TXT 导入）、`export_epub.py`（EPUB 导出），全部只依赖 Python 标准库。机制细节见各 Skill 的 `references/` 目录。

---

## 项目结构

```
ai-fiction-writer/
├── README.md
├── CHANGELOG.md                # 更新日志
├── LICENSE
├── .gitignore
├── package.json                # npm 包与 DSH 插件清单
├── cordis.patch.yml            # DSH 插件装配
├── index.js                    # 插件入口：注册 10 个 Skill、常驻导航、角色合演配置
├── client.js                   # 插件页设置卡（角色合演开关）
├── icon.svg
├── locale/
│   ├── en.json                 # 插件英文标题与描述
│   └── zh.json                 # 插件中文标题与描述
└── 纯净版skill/
    ├── PRD.md                    # 产品架构与需求
    ├── 写作工作流.md              # 完整工作流
    ├── novel-analyze/
    │   └── references/           # 拆文方法论、文风学习指南
    ├── novel-character/
    │   └── references/           # 人物设计方法论
    ├── novel-knowledge/
    ├── novel-outline/
    ├── novel-worldbuilding/
    │   └── references/           # 世界地图构建方法
    ├── novel-logic/
    ├── novel-progress/
    ├── novel-writing/
    ├── novel-humanizer/
    ├── novel-review/
    └── scripts/                  # 辅助脚本
        ├── init_workspace.py
        ├── build_context.py
        ├── novel_status.py
        ├── generate_logic_matrix.py
        ├── generate_map.py
        └── test_data/
```

---

## 更新日志

详见 [CHANGELOG.md](CHANGELOG.md)。

- **2026-12-17**：发布到 npm（`ai-fiction-writer@1.3.1`）；每场最多角色数改为自由填写（任意 ≥1 的整数）。
- **2026-12-16**：角色合演（实验）——插件新增总开关与设置卡（默认关闭）；`novel-writing` 增加可选的角色合演步骤；每本书可用 `character_ensemble` 单独关闭。
- **2026-12-16**：流程优化——常驻导航加入开书提问与「阶段 / 下一步」提示；新增 `build_context.py`（写前上下文包）和 `novel_status.py`（进度、字数、伏笔体检）；统一字数同步规则。
- **2026-12-16**：DSH 体验优化——插件增加常驻创作导航，新增 `init_workspace.py` 一键初始化工作区，修正 `chapters/` 路径与状态命令说明；插件介绍改为以「它能帮你什么 / 适合谁」为主的收益导向写法。
- **2026-12-15**：发布 DSH 插件包——注册 10 个 Skill，支持在 DSH 插件市场安装；详见 [CHANGELOG.md](CHANGELOG.md)。
- **2026-10-10**：新增方法论参考文档——`novel-analyze` 补充拆文方法论与文风学习指南，`novel-character` 补充人物设计方法论，`novel-worldbuilding` 补充世界地图构建方法。全部为从参考小说拆解学习中沉淀的通用方法论（不含具体作品内容），既有 Skill 正文未改动。
- **2026-06-28**：首次发布，十大 Skill 体系 + PRD + 写作工作流 + 辅助脚本。

---

## 适用题材

本版本为**通用抽象版**，不含任何具体作品、角色、时代、世界观内容，所有设定都由你自己填。已验证可适配：

- 都市穿越 / 年代重生
- 玄幻 / 仙侠 / 奇幻
- 科幻 / 末世
- 言情 / 悬疑 / 历史

## 常见问题

**角色合演费 token 吗？**

费。每多一个角色就多一次子智能体调用。所以它默认关闭，建议只在群像、对手戏这类场景开；一个人赶路的戏关着。

**角色子智能体会把我的正文改掉吗？**

不会。演员只输出提案，不写整章、不改文件、不看后文。最后写进正文的，是导演（主对话）裁决后的版本。

**我不想要角色合演，只想要原来的十个 Skill？**

可以。角色合演默认关闭，关着时写作流程与原来完全一致，不会创建任何角色子智能体。

**数据存在哪？**

全部在你工作区的 `.novel/` 和 `chapters/` 目录里，纯 Markdown 和 JSON，可以用 Git 管理。没有服务器，没有订阅费。

---

## 贡献

欢迎提交 Issue 与 PR。  
在扩展新 Skill 时，请先阅读 `novel-writing/SKILL.md` 中关于上下文注入与修改模式的规范，确保新 Skill 能与现有体系协同。

---

## 许可证

MIT © Wooooooooood
