---
name: novel-progress
description: 小说进度管理工具。管理章节树、字数统计、写作状态标记、进度追踪、钩子管理、写作日历。当用户需要查看/更新小说进度、统计字数、标记章节状态、生成写作报告、追踪伏笔回收时使用。触发词：进度、字数、章节状态、写作报告、统计、钩子、伏笔。
---

# Novel Progress — 小说进度管理

管理 `chapters/` 目录下的章节结构、字数统计、状态流转、钩子追踪与写作日历。

> **核心原则**：进度管理不仅是字数统计，更是伏笔、质量、节奏的可视化仪表盘。

## 工作区规范

```
chapters/
├── vol1-{卷名}/
│   ├── ch01-{标题}.md
│   └── ch02-{标题}.md
└── vol2-{卷名}/
    └── ...

.novel/
├── config.yaml             # 全局配置
├── progress/
│   ├── progress.json       # 进度数据
│   └── calendar.json       # 写作日历
└── tracking/
    ├── hooks.json          # 钩子/伏笔追踪（含 debts 读者欠账台账）
    ├── arcs.json           # 故事弧线追踪
    ├── 修改记录.md
    └── snapshots/          # 章节时点快照（chNN.md，snapshot_at.py --write 生成）
```

## 文件命名规范

- 卷文件夹：`vol{N}-{卷名}/`（如 `vol1-开篇/`）
- 章节文件：`ch{NN}-{标题}.md`（如 `ch01-开局.md`）
- 卷名和章节标题使用中文

## 核心操作

> **状态体检**：需要快速了解当前进度、字数差异、到点伏笔或缺失文件时，先运行 `python3 .novel/scripts/novel_status.py`（只读，不会改文件）；以脚本扫描结果为准，再按差异同步 `.novel/progress/progress.json`。

### 1. 扫描章节树

扫描 `chapters/` 目录，构建卷→章的树形结构：
1. 按文件夹分组（卷）
2. 每卷内按文件名排序（ch01, ch02...）
3. 读取每章 frontmatter 和字数

### 2. 字数统计

- **中文字符数**：统计汉字、\u4e00-\u9fff 范围内的字符
- **总字数**：所有章节中文字符累加
- **卷字数**：单卷内所有章节累加
- **今日字数**：对比 `progress.json` 中上次记录的字数差

**字数同步规则**（与 novel-writing 保持一致）：
1. 每次修改正文后同步：
   - 字数变化 > 500 字：必须同步章节文件 front matter 中的 `word_count`、`.novel/progress/progress.json` 中对应章节的 `word_count` 与 `total_words`、`last_modified` 时间戳
   - 字数变化 10–500 字：建议同步
   - 字数变化 < 10 字：可忽略
   - 涉及关键设定、人物关系转折、时间线或专业细节的修改：无论字数多少都必须同步
2. humanizer/review 报告中的字数也必须同步更新
3. 禁止 front matter、progress.json、报告三者字数不一致
4. **小改动例外**：单次修改低于 500 字且未涉及关键设定时，可跳过字数元数据同步，也不重新生成质检报告，但必须在 `.novel/tracking/修改记录.md` 记录

### 3. 章节状态流转

状态定义（存储在 `progress.json`）：
- `pending` — 未写（灰色）
- `draft` — 草稿（黄色）
- `polishing` — 精修（蓝色）
- `final` — 定稿（绿色）

标记状态（DSH 环境没有 `novel:` 命令行，直接编辑 `.novel/progress/progress.json` 中对应章节的 `status` 字段）：
- 标记为草稿：`status` 改为 `draft`
- 标记为精修：`status` 改为 `polishing`
- 标记为定稿：`status` 改为 `final`

**修改后的状态规则**：
- 章节状态为 `final` 时，修改后原则上自动降级为 `polishing`
- 修改模式下不自动触发完整质检，因此状态只降级，不重新评分
- 用户要求质检并达到标准后，可手动重新标记为 `final`
- 小改动（<500字）且未涉及关键设定时，可保持原状态不变，但必须在 修改记录.md 中记录
- 涉及关键设定、人物关系转折、时间线、专业细节的修改：无论字数多少都必须降级

**用户直接修改正文处理规则**：
1. 当用户说"我又调整了一下""我改了一下"时，先读取当前正文，确认用户版本
2. 不要擅自修改正文，只同步元数据（切片、progress、tracking）
3. 在 `.novel/tracking/修改记录.md` 中标注："用户直接修改正文，AI 同步切片与 tracking"
4. 若用户明确要求 AI 参与修正，方可动正文
5. 若用户单次修改低于 500 字且未要求质检，仅记录修改事实，不做汇总、不跑质检、不同步字数元数据

### 4. 进度数据格式

`.novel/progress/progress.json`：
```json
{
  "daily_target": 6000,
  "total_target": 3000000,
  "anchor_date": "{锚点日期}",
  "current_chapter": 3,
  "current_volume": 1,
  "volumes": [
    {
      "id": "vol1",
      "title": "{卷名}",
      "period": "{故事时间范围}",
      "arc": "{卷弧线}",
      "chapters": [
        {
          "file": "ch01-{标题}.md",
          "title": "{标题}",
          "status": "final",
          "word_count": 6000,
          "story_date": "{日期}",
          "last_modified": "2026-06-01T10:00:00Z",
          "quality_score": 85
        }
      ]
    }
  ],
  "writing_log": [
    {"date": "2026-06-01", "words_added": 6000, "chapter": 1, "quality_score": 85}
  ]
}
```

### 5. 钩子/伏笔追踪

`.novel/tracking/hooks.json`：
```json
{
  "hooks": [
    {
      "id": "hook-001",
      "type": "悬念钩子",
      "description": "{钩子描述}",
      "chapter_set": 1,
      "chapter_payoff": 5,
      "status": "pending",
      "priority": "high"
    },
    {
      "id": "hook-002",
      "type": "危机钩子",
      "description": "{钩子描述}",
      "chapter_set": 3,
      "chapter_payoff": null,
      "status": "active",
      "priority": "high"
    }
  ],
  "stats": {
    "total_hooks": 2,
    "active_hooks": 1,
    "resolved_hooks": 0,
    "overdue_hooks": 0
  }
}
```

**钩子类型**：
| 类型 | 说明 | 示例 |
|------|------|------|
| 悬念钩子 | 制造未解之谜 | "他打开门，看到的却是——" |
| 危机钩子 | 突发的危机 | 电话响起，传来噩耗 |
| 揭秘钩子 | 揭露重要信息 | "其实，我早就知道你是穿越者" |
| 期待钩子 | 铺垫即将发生的好事 | 明天就是决赛，他准备好了 |
| 情感钩子 | 关系转折 | 她看着他，眼中第一次有了异样的光芒 |
| 选择钩子 | 两难抉择 | 事业还是爱情，他必须选一个 |
| 伏笔钩子 | 为后文铺垫 | 看似无关的细节，后期成为关键 |

**钩子管理规则**：
- 每章至少1个钩子
- 每个钩子必须在10章内回收（长篇可放宽至20章）
- 超过20章未回收的钩子标记为`overdue`，触发预警
- 回收时必须达到读者预期，不能烂尾

#### 伏笔状态机（planned → planted → progressing → resolved / abandoned）

钩子只是「章尾牵引」，伏笔才是「跨章承诺」。伏笔比钩子管得更细，单独走状态机：

| 状态 | 含义 | 进入条件 |
|------|------|---------|
| `planned` | 计划中 | 大纲里写了、还没在正文出现 |
| `planted` | 已埋设 | 正文里出现，登记 `chapter_set` |
| `progressing` | 推进中 | 正文再次提及/加码，登记推进章节 |
| `resolved` | 已回收 | 正文兑现，登记 `chapter_payoff` |
| `abandoned` | 已弃用 | 作者决定不收，需写明原因 |

`.novel/tracking/hooks.json` 中每条伏笔除原有字段外，增加：

```json
{
  "id": "hook-003",
  "type": "伏笔钩子",
  "description": "{伏笔描述}",
  "status": "planted",
  "chapter_set": 3,
  "chapter_payoff": null,
  "expected_payoff_chapter": 12,
  "progress_chapters": [7, 9],
  "priority": "high",
  "abandon_reason": null
}
```

**排期与预警**：
- 埋设时就必须填 `expected_payoff_chapter`（预期回收章），不允许填 null 就埋设
- `expected_payoff_chapter` 到了还没 `resolved`：标记 `overdue`，在写作报告里单独列出
- 活跃伏笔（planted + progressing）超过 15 条：主动提醒作者清理，要么排期、要么弃用
- 每次写新章前，先读活跃伏笔列表，把「本章该推进/该回收的伏笔」列进写作对照表

#### 读者欠账台账（追读力）

网文留人的关键不是「埋了多少钩子」，而是「欠读者的账还了没有」。在 `.novel/tracking/hooks.json` 里增加一个 `debts` 数组，按章记账：

```json
{
  "debts": [
    {
      "chapter": 5,
      "promise": "{本章向读者许下的承诺，如‘下章揭示玉佩来历’}",
      "type": "钩子 | 爽点 | 情绪 | 信息",
      "status": "owed | paid",
      "paid_in_chapter": null
    }
  ]
}
```

**欠账铁律**：
- 每章结尾向读者许下的承诺（钩子、期待、情绪），必须登记为 `owed`
- **上一章还有 `owed` 的账，不许开新的钩子**——先把旧账还了，再埋新的
- 还账时把对应条目改为 `paid` 并填 `paid_in_chapter`，必须让读者感受到兑现，不能悄悄略过
- 每章动笔前的对照表里，必须列出「上章欠账」清单，未还清的不许进入下一章

> 这条规则与 novel-logic 的「场景进入状态」配合：进入状态写「读者此刻在等什么」，退出状态写「本章还了什么账、新欠了什么账」。

### 6. 章节时点快照（回看任意一章）

每写完一章（或改完关键设定）后，存一份「第 N 章时点快照」，以后可以拨回那一章，看当时的人物状态、知情边界、伏笔和欠账：

```bash
# 章末存档：把角色状态 / 知情边界 / 时间线 / 伏笔 / 上下文 + 伏笔欠账 + 章节列表
# 存到 .novel/tracking/snapshots/chNN.md
python3 .novel/scripts/snapshot_at.py --chapter 12 --write

# 回看第 12 章时点
python3 .novel/scripts/snapshot_at.py --chapter 12

# 列出已存档快照
python3 .novel/scripts/snapshot_at.py --list
```

- 没有存档时，脚本会用 progress.json / hooks.json（伏笔与欠账）/ 切片清单重建结构化视图；**角色状态与知情边界只有存档才能还原**
- 存档是历史快照，不会随之后的修改自动变化；确实要覆盖已有存档时加 `--force`
- 写新章前想确认「第 12 章的时候谁知道什么」，用 `--chapter 12` 回看，不要凭记忆

### 7. 修改模式与字数同步

**修改模式下**：
- 字数变化 > 500 字：必须同步 `word_count` 和 `progress.json`
- 字数变化 10–500 字：建议同步；<500 字且未涉及关键设定时可跳过字数元数据同步
- 涉及关键设定、人物关系转折、时间线、专业细节的修改：无论字数多少都要完整同步

**修改记录**：
- 任何修改都应在 `.novel/tracking/修改记录.md` 中记录
- 记录内容：修改时间、范围、原因、影响评估、是否同步元数据

### 8. 写作日历

`.novel/progress/calendar.json`：
```json
{
  "entries": [
    {
      "date": "2026-06-01",
      "chapter": 1,
      "words_written": 6000,
      "time_spent_minutes": 120,
      "quality_score": 85,
      "mood": "顺畅",
      "notes": "开篇顺利，钩子设置成功"
    }
  ],
  "stats": {
    "total_days": 1,
    "total_words": 6000,
    "avg_daily": 6000,
    "best_day": "2026-06-01",
    "best_words": 6000,
    "current_streak": 1,
    "longest_streak": 1
  }
}
```

**写作日历规则**：
- 目标日更{目标字数}字，最低{最低字数}字
- 连续断更>3天触发预警
- 单章质量<70分触发修改流程
- 记录心情和notes，回顾写作状态

### 9. 生成写作报告

报告内容：
- 当前总字数 / 目标字数 / 完成百分比
- 各卷字数分布
- 今日/本周/本月字数趋势
- 章节状态统计（未写/草稿/精修/定稿 各多少章）
- 按当前速度预计完本日期
- **钩子状态统计**（活跃/已回收/逾期）
- **质量趋势**（最近10章评分变化）

## 状态栏显示

建议格式：
```
今日 {X}/{目标} 字 | 第 {N} 章 | 故事时间：{日期} | 活跃钩子：{N} | 质量：{分数}
```

## 与 novel-review skill 的配合

1. 每章写完后，novel-review给出质量评分
2. 评分写入progress.json的quality_score
3. 质量<70分触发修改流程
4. 修改完成后重新评分，直到达标
