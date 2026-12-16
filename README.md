# AI 小说创作助手（ai-fiction-writer）

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> 一套面向长篇网络小说的「人机协作」创作系统：把小说创作从「一次性生成」变成**可管理、可追溯、可质检**的工程流程。

`ai-fiction-writer` 是一套本地化、模块化、Skill 化的 AI 小说创作工作流。核心不是让 AI 替你写完一本，而是让 AI 帮你管理素材、执行规范、检查质量；**创意与决策权始终掌握在作者手里**。

## 它能帮你什么

- **写前先拦住吃书**：动笔前读前情、角色状态、时间线、伏笔和冻结逻辑；先给场景微逻辑卡与细纲，等你确认后再写正文。
- **长篇一致性有文件兜底**：角色卡、关系图谱、世界地图、历法、物价表、知情边界、逻辑矩阵、进度与钩子都落在 `.novel/`，可以用 Git 追踪、回滚和复用。
- **人机分工明确**：AI 负责整理素材、执行规范、检查质量与提出建议；作者保留创意和最终决定权，小改动走轻量修改流程。
- **全链路十个 Skill**：扫榜拆文、卷章大纲、角色、知识库、世界构建、逻辑预防、进度、正文、去 AI 味质检、多视角审稿，按需加载。
- **可选角色合演（实验）**：写正文前让在场关键角色各自由子智能体先演一遍，再由导演统稿、逻辑/审稿做裁判；默认关闭，可在插件设置里打开，并按书单独关闭。
- **在 DSH 里开箱即用**：装好即注册 10 个 Skill；常驻导航替你选技能，`init_workspace.py` 一键建好 `.novel/` 与 `chapters/`；写前用 `build_context.py` 生成上下文包，`novel_status.py` 一行体检。

## 适合谁

- 写到中后期开始吃书、角色 OOC、时间线对不上的长篇作者；
- 想把 AI 当成「资料员 + 编辑 + 质检」而不是代笔的作者；
- 希望小说数据留在本地、可以进 Git 管理的人。

---

## 安装（DeepSeek Harness 插件）

本仓库同时是一个 DSH 插件包：安装后会在会话里注册下面 10 个 Skill，直接用中文描述写作需求或点名技能即可，例如「用 novel-outline 帮我排第一卷大纲」。

- **DSH Desktop**：打开 **插件 → 添加插件**，填 `Wooooooooood/ai-fiction-writer`；也可在插件市场搜索 **AI fiction writer**。
- **命令行**：`dsh plugin --profile <你的 profile> add github:Wooooooooood/ai-fiction-writer`

插件本身注册 Skill、提供一段常驻的创作导航提示和一个「角色合演（实验）」设置卡（默认关闭），并附送一组可选 Python 脚本（`init_workspace.py`、`build_context.py`、`novel_status.py`、`generate_logic_matrix.py`、`generate_map.py`），不新增工具、不发起网络请求、不额外申请权限；创作数据仍全部保存在你工作区的 `.novel/` 目录里。技能正文里用到的 `.novel/scripts/*.py` 若工作区还没有，按技能加载时给出的提示，把插件自带的脚本复制过去即可。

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

## 快速开始

1. 克隆本仓库到本地：
   ```bash
   git clone https://github.com/Wooooooooood/ai-fiction-writer.git
   cd ai-fiction-writer
   ```

2. 阅读顶层文档了解整体架构：
   - `纯净版skill/PRD.md` —— 产品需求与架构设计
   - `纯净版skill/写作工作流.md` —— 完整工作流与命令清单

3. 按需查阅对应 Skill：
   - `纯净版skill/novel-writing/SKILL.md`
   - `纯净版skill/novel-logic/SKILL.md`
   - `纯净版skill/novel-worldbuilding/SKILL.md`
   - ……

4. 运行辅助脚本（可选）：
   ```bash
   python3 纯净版skill/scripts/generate_logic_matrix.py --help
   python3 纯净版skill/scripts/generate_map.py --help
   ```

---

## 核心原则

1. **零服务端**：所有创作数据以本地文件形式存在，100% 可 Git 追踪。
2. **文件即数据**：Markdown 供人编辑，HTML/JSON 供 AI 消费，双备份自动同步。
3. **Skill 化拆解**：每个 Skill 独立、可组合、可按需调用。
4. **人主导 + AI 辅助**：AI 负责执行、检查、建议；作者保留最终决策权。
5. **修改模式优先**：小改动（<500 字）可跳过完整流程，避免消耗过多 token。

---

## 项目结构

```
ai-fiction-writer/
├── README.md
├── CHANGELOG.md                # 更新日志
├── LICENSE
├── .gitignore
├── package.json                # DSH 插件清单（dsh.bundle）
├── cordis.patch.yml            # DSH 插件装配
├── index.js                    # 读取并注册 10 个 Skill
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

- **2026-12-16**：角色合演（实验）——插件新增总开关与设置卡（默认关闭）；`novel-writing` 增加可选的角色合演步骤；每本书可用 `character_ensemble` 单独关闭。
- **2026-12-16**：流程优化——常驻导航加入开书提问与「阶段 / 下一步」提示；新增 `build_context.py`（写前上下文包）和 `novel_status.py`（进度、字数、伏笔体检）；统一字数同步规则。
- **2026-12-16**：DSH 体验优化——插件增加常驻创作导航，新增 `init_workspace.py` 一键初始化工作区，修正 `chapters/` 路径与状态命令说明；插件介绍改为以「它能帮你什么 / 适合谁」为主的收益导向写法。
- **2026-12-15**：发布 DSH 插件包——注册 10 个 Skill，支持在 DSH 插件市场安装；详见 [CHANGELOG.md](CHANGELOG.md)。
- **2026-10-10**：新增方法论参考文档——`novel-analyze` 补充拆文方法论与文风学习指南，`novel-character` 补充人物设计方法论，`novel-worldbuilding` 补充世界地图构建方法。全部为从参考小说拆解学习中沉淀的通用方法论（不含具体作品内容），既有 Skill 正文未改动。
- **2026-06-28**：首次发布，十大 Skill 体系 + PRD + 写作工作流 + 辅助脚本。

---

## 适用题材

本版本为**通用抽象版**，已去掉任何具体作品、角色、时代、世界观内容。可通过配置适配：

- 都市穿越 / 年代重生
- 玄幻 / 仙侠 / 奇幻
- 科幻 / 末世
- 言情 / 悬疑 / 历史

---

## 贡献

欢迎提交 Issue 与 PR。  
在扩展新 Skill 时，请先阅读 `novel-writing/SKILL.md` 中关于上下文注入与修改模式的规范，确保新 Skill 能与现有体系协同。

---

## 许可证

MIT © Wooooooooood
