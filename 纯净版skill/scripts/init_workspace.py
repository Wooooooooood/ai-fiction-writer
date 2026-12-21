#!/usr/bin/env python3
"""Initialize a novel workspace for the ai-fiction-writer skills.

Creates the .novel/ data tree and chapters/ directory in the given project
folder, and copies the bundled helper scripts into .novel/scripts/.
Existing files are never overwritten, so the command is safe to re-run.

Usage:
    python3 init_workspace.py [project_dir] [--title 书名] [--genre 题材]
                              [--target-words 1000000] [--daily-target 3000]
                              [--anchor-date 2026-01-01]
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent

DIRECTORIES = [
    ".novel/outline/细纲",
    ".novel/characters/new",
    ".novel/knowledge/timeline",
    ".novel/knowledge/economy",
    ".novel/knowledge/culture",
    ".novel/knowledge/refs",
    ".novel/knowledge/benchmark",
    ".novel/worldbuilding/map",
    ".novel/worldbuilding/timeline",
    ".novel/worldbuilding/factions",
    ".novel/worldbuilding/identities",
    ".novel/worldbuilding/systems",
    ".novel/worldbuilding/culture",
    ".novel/logic/scene-cards",
    ".novel/logic/paragraph-checks",
    ".novel/logic/reports",
    ".novel/tracking/review-reports",
    ".novel/progress/slices",
    ".novel/progress/context",
    ".novel/humanizer/reports",
    ".novel/references",
    ".novel/benchmarks",
    ".novel/skills",
    ".novel/scripts",
    "chapters",
]

HELPER_FILES = [
    "build_context.py",
    "novel_status.py",
    "generate_logic_matrix.py",
    "generate_map.py",
    "scan_ai_flavor.py",
    "snapshot_at.py",
    "rename_character.py",
    "import_txt.py",
    "export_epub.py",
    "README.md",
]


def json_text(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def yaml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def initial_files(args) -> dict:
    config = (
        "# ai-fiction-writer 项目配置\n"
        f"title: {yaml_string(args.title)}\n"
        f"genre: {yaml_string(args.genre)}\n"
        f"platform: {yaml_string(args.platform)}\n"
        f"stage: {yaml_string(args.stage)}\n"
        "# 角色合演（实验）：仅在插件总开关开启时生效；设为 false 可单独关闭本书\n"
        "character_ensemble: true\n"
        f"anchor_date: {yaml_string(args.anchor_date)}\n"
        f"target_words: {args.target_words}\n"
        f"chapter_words: {args.chapter_words}\n"
        f"daily_target: {args.daily_target}\n"
    )
    outline = (
        "---\n"
        f"novel_title: {yaml_string(args.title)}\n"
        f"anchor_date: {yaml_string(args.anchor_date)}\n"
        "total_chapters: 0\n"
        "current_chapter: 0\n"
        "---\n\n"
        "# 大纲\n\n"
        "> 在这里维护卷章大纲；每章细纲放在 `.novel/outline/细纲/`。\n"
    )
    progress = {
        "daily_target": args.daily_target,
        "total_target": args.target_words,
        "anchor_date": args.anchor_date,
        "current_chapter": 0,
        "current_volume": 1,
        "volumes": [],
        "writing_log": [],
    }
    calendar = {
        "entries": [],
        "stats": {
            "total_days": 0,
            "total_words": 0,
            "avg_daily": 0,
            "best_day": None,
            "best_words": 0,
            "current_streak": 0,
            "longest_streak": 0,
        },
    }
    hooks = {
        "hooks": [],
        "stats": {
            "total_hooks": 0,
            "active_hooks": 0,
            "resolved_hooks": 0,
            "overdue_hooks": 0,
        },
    }
    return {
        ".novel/config.yaml": config,
        ".novel/outline/outline.md": outline,
        ".novel/progress/progress.json": json_text(progress),
        ".novel/progress/calendar.json": json_text(calendar),
        ".novel/tracking/hooks.json": json_text(hooks),
        ".novel/tracking/arcs.json": json_text({"arcs": []}),
        ".novel/tracking/上下文.md": "# 上下文\n\n> 每章写完后记录关键上下文摘要。\n",
        ".novel/tracking/角色状态.md": "# 角色状态\n\n",
        ".novel/tracking/时间线.md": "# 时间线\n\n",
        ".novel/tracking/伏笔.md": "# 伏笔\n\n",
        ".novel/tracking/修改记录.md": "# 修改记录\n\n",
        ".novel/tracking/知情边界.md": "# 知情边界\n\n",
        ".novel/tracking/逻辑矩阵.md": "# 逻辑矩阵\n\n",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="初始化 ai-fiction-writer 小说工作区（只补缺失文件，不覆盖已有内容）")
    parser.add_argument("project", nargs="?", default=".", help="项目目录，默认当前目录")
    parser.add_argument("--title", default="未命名", help="书名")
    parser.add_argument("--genre", default="", help="题材，例如 都市穿越 / 玄幻")
    parser.add_argument("--platform", default="", help="目标平台，例如 起点 / 番茄 / 知乎")
    parser.add_argument("--stage", default="选题", help="项目阶段：选题 / 大纲 / 设定 / 开写 / 精修")
    parser.add_argument("--target-words", type=int, default=1_000_000, help="全书目标字数")
    parser.add_argument("--chapter-words", type=int, default=3000, help="单章目标字数")
    parser.add_argument("--daily-target", type=int, default=3000, help="日更目标字数")
    parser.add_argument("--anchor-date", default="", help="故事锚点日期，例如 1998-03-15")
    args = parser.parse_args()

    root = Path(args.project).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)

    for rel in DIRECTORIES:
        (root / rel).mkdir(parents=True, exist_ok=True)

    created = []
    skipped = []
    for rel, content in initial_files(args).items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            skipped.append(rel)
            continue
        target.write_text(content, encoding="utf-8")
        created.append(rel)

    for name in HELPER_FILES:
        source = HERE / name
        if not source.is_file():
            continue
        target = root / ".novel" / "scripts" / name
        if target.exists():
            skipped.append(str(target.relative_to(root)))
            continue
        shutil.copyfile(source, target)
        created.append(str(target.relative_to(root)))

    print(f"已初始化小说工作区：{root}")
    print(f"新建文件 {len(created)} 个，保留已有文件 {len(skipped)} 个。")
    for rel in created:
        print(f"  + {rel}")
    if skipped:
        print("已存在的文件未被覆盖，例如：")
        for rel in skipped[:8]:
            print(f"  = {rel}")
    print("下一步：可运行 .novel/scripts/novel_status.py 查看阶段与待补项；写正文前运行 .novel/scripts/build_context.py 生成上下文包。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
