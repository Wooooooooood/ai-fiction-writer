# 辅助脚本

本目录提供小说创作工作流的辅助脚本。

---

## 0. init_workspace.py

**功能**：初始化小说工作区（`.novel/` 与 `chapters/` 骨架），生成基础配置、进度与追踪文件，并把辅助脚本复制到 `.novel/scripts/`。只补缺失文件，不覆盖已有内容。

### 用法

```bash
# 在当前目录初始化（默认书名「未命名」）
python3 init_workspace.py

# 指定项目目录、书名、题材与目标字数
python3 init_workspace.py ~/novels/我的新书 --title "书名" --genre "都市穿越" --target-words 1200000
```

参数：`--title`、`--genre`、`--platform`、`--stage`、`--target-words`、`--chapter-words`、`--daily-target`、`--anchor-date`（故事锚点日期）。

配置新增 `character_ensemble: true`（角色合演实验；受插件「角色合演」总开关控制，设为 `false` 可单独关闭本书）。

---

## 1. generate_logic_matrix.py

**功能**：扫描正文中的 `<!-- LOGIC: ... -->` 注释，自动生成逻辑矩阵。

### 用法

```bash
# 处理单章
python generate_logic_matrix.py chapters/vol1-开篇/ch05-示例.md

# 批量处理整个 chapters 目录
python generate_logic_matrix.py chapters/ -o .novel/tracking/逻辑矩阵.md

# 同时输出到控制台
python generate_logic_matrix.py chapters/ -o .novel/tracking/逻辑矩阵.md --stdout
```

### 输入格式

在正文初稿的每个段落前添加 HTML 注释：

```markdown
<!-- LOGIC: time=09:15 | loc=公司会议室 | present=主角,李总 | info=主角知道B，李总不知道C -->

主角推门进来，李总已经在会议室坐了十分钟。
```

### 输出格式

生成 `.novel/tracking/逻辑矩阵.md`：

```markdown
# 逻辑矩阵

## 第 5 章 ch05-示例

| 时间 | 地点 | 在场人物 | 信息状态 | 上下文 |
|------|------|---------|---------|--------|
| 09:15 | 公司会议室 | 主角,李总 | 主角知道B，李总不知道C | 主角推门进来，李总已经在会议室坐了十分钟。... |
```

---

## 2. generate_map.py

**功能**：读取 `worldbuilding/map/*.json` 坐标数据，生成 SVG 静态地图和 HTML 交互地图。

### 用法

```bash
# 生成世界地图
python generate_map.py .novel/worldbuilding/map/world-map.json -o .novel/worldbuilding/map/

# 生成城市地图
python generate_map.py .novel/worldbuilding/map/cities/东海城.json -o .novel/worldbuilding/map/cities/ -w 600 -ht 400

# 只生成 SVG，不生成 HTML
python generate_map.py .novel/worldbuilding/map/world-map.json -o .novel/worldbuilding/map/ --no-html
```

### 输入 JSON 格式

```json
{
  "name": "东海城",
  "level": "L2",
  "coordinates": {"relative_to": "东大陆", "x": 0.7, "y": 0.3},
  "districts": {
    "上城区": {"level": "L3", "unlocked_by": "ch03", "coordinates": {"x": 0.3, "y": 0.2}},
    "下城区": {"level": "L3", "unlocked_by": "ch05", "coordinates": {"x": 0.7, "y": 0.6}}
  },
  "connections": [
    {"to": "青云镇", "method": "马车", "time": "6h"}
  ],
  "fog_of_war": ["北郊矿山", "西海岸线"]
}
```

### 输出文件

- `{map-name}.svg`：静态 SVG 地图
- `{map-name}.html`：可点击交互的 HTML 地图

---

## 3. build_context.py

**功能**：为某一章生成写前上下文包（`.novel/progress/context/ch{NN}-context.md`），汇总基本配置、本章细纲、最近切片、追踪文件、活跃伏笔、冻结逻辑状态与按需查阅的文件索引。缺失内容会写进包里，不会报错中断。

### 用法

```bash
# 默认按进度/已写章节推算下一章
python3 .novel/scripts/build_context.py

# 指定章节与带入的切片数量
python3 .novel/scripts/build_context.py --chapter 12 --slices 10
```

建议每章开写前运行；读它作为上下文入口，缺失或存疑处再回原始文件核对。

---

## 4. novel_status.py

**功能**：只读查看项目状态与一致性问题：统计章节/汉字数、对比 progress.json、列出到点或逾期伏笔、缺失切片与细纲，并给出下一步建议。

### 用法

```bash
python3 .novel/scripts/novel_status.py
python3 .novel/scripts/novel_status.py --json
```

---

## 依赖

所有脚本均只依赖 Python 标准库，无需安装第三方包。

---

## 集成到工作流

### novel-writing 流程

0. **开写前**：运行 `build_context.py` 生成当前章节上下文包；写完后/修改后用 `novel_status.py` 检查进度、字数与伏笔差异
1. **写作模式 - 每章写完后**：调用 `generate_logic_matrix.py` 生成本章逻辑矩阵
2. **修改模式 - 涉及时间/地点/人物/信息变化后**：调用 `generate_logic_matrix.py` 更新逻辑矩阵
3. **定稿前**：确认 HTML 注释已清理，避免注释进入最终正文

### novel-worldbuilding 流程

1. **动态地图解锁后**：作者确认 `map-update-suggestion.md`，写入 `.md` + `.json`
2. **立即调用** `generate_map.py` 重新生成 `.svg` + `.html`
3. **设定变更涉及地理/地点后**：重新生成受影响层级的地图

### novel-logic 流程

1. **章末**：调用 `generate_logic_matrix.py` 生成本章逻辑矩阵
2. **修改模式**：涉及逻辑信息变化时更新逻辑矩阵
3. **初始化冻结状态前**：确认逻辑矩阵已是最新

### 修改模式注意事项

- 用户说"改"时，**只执行最小化修改**，不重新跑完整写作流程
- 修改涉及字数变化 > 500 字时，同步 `word_count` / `progress.json`；10–500 字建议同步
- 修改涉及逻辑信息变化时，调用 `generate_logic_matrix.py`
- 小改动（<500字）且未涉及关键设定时，可跳过脚本调用
- 修改后状态从 `final` 自动降为 `polishing`，不自动触发完整质检
