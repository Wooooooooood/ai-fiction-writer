#!/usr/bin/env python3
"""Build a compact context pack for one chapter of an ai-fiction-writer project.

Usage:
    python3 build_context.py [--chapter N] [--slices 10] [--root DIR]

Reads the project's .novel/ data (config, current beat sheet, recent chapter
slices, tracking files, active hooks) and writes
.novel/progress/context/ch{NN}-context.md. Missing files are reported in the
pack instead of failing, so the command is safe on a fresh or partial project.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
from pathlib import Path


def parse_simple_yaml(text: str) -> dict:
    fields = {}
    for line in text.splitlines():
        m = re.match(r'^([A-Za-z0-9_-]+):\s*(.*)$', line)
        if not m:
            continue
        value = m.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        fields[m.group(1)] = value
    return fields


def read_text(path: Path) -> str | None:
    if not path.is_file():
        return None
    try:
        return path.read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError):
        return None


def clip(text: str, limit: int, source: str) -> str:
    body = text.strip()
    if len(body) <= limit:
        return body
    return body[:limit].rstrip() + f"\n\n…（已截断，完整内容见 {source}）"


def chapter_entries(root: Path) -> list[tuple[int, Path]]:
    entries = []
    chapters = root / 'chapters'
    if not chapters.is_dir():
        return entries
    for path in sorted(chapters.rglob('*.md')):
        m = re.match(r'^ch(\d+)(?:[-_ ].*)?$', path.stem, re.I)
        if m:
            entries.append((int(m.group(1)), path))
    entries.sort(key=lambda item: (item[0], str(item[1])))
    return entries


def find_beat_sheet(root: Path, number: int) -> Path | None:
    folder = root / '.novel' / 'outline' / '细纲'
    if not folder.is_dir():
        return None
    pattern = re.compile(r'^ch0*' + str(number) + r'(?![0-9])', re.I)
    for path in sorted(folder.glob('*.md')):
        if pattern.match(path.stem):
            return path
    return None


def slice_entries(root: Path) -> list[tuple[int, Path]]:
    entries = []
    folder = root / '.novel' / 'progress' / 'slices'
    if not folder.is_dir():
        return entries
    for path in sorted(folder.glob('*.md')):
        m = re.search(r'ch0*(\d+)', path.name, re.I)
        if m:
            entries.append((int(m.group(1)), path))
    entries.sort(key=lambda item: item[0])
    return entries


def active_hooks(root: Path) -> list[dict] | None:
    path = root / '.novel' / 'tracking' / 'hooks.json'
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None
    hooks = data.get('hooks', []) if isinstance(data, dict) else []
    done = {'resolved', 'done', 'closed', '已回收', '完成'}
    return [
        hook for hook in hooks
        if isinstance(hook, dict) and str(hook.get('status', '')).lower() not in done
    ]


def list_markdown(root: Path, sub: str, limit: int) -> list[str]:
    folder = root / '.novel' / sub
    if not folder.is_dir():
        return []
    files = sorted(folder.rglob('*.md'))
    return [str(path.relative_to(root)).replace('\\', '/') for path in files[:limit]]


def main() -> int:
    parser = argparse.ArgumentParser(description='生成 ai-fiction-writer 的章节上下文包')
    parser.add_argument('--chapter', type=int, default=None, help='目标章节号；默认按进度/已写章节推算下一章')
    parser.add_argument('--slices', type=int, default=10, help='最多带入最近多少章的切片（默认 10）')
    parser.add_argument('--root', default='.', help='项目根目录，默认当前目录')
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    config_path = root / '.novel' / 'config.yaml'
    config = parse_simple_yaml(read_text(config_path) or '')
    chapters = chapter_entries(root)

    progress_path = root / '.novel' / 'progress' / 'progress.json'
    try:
        progress = json.loads(progress_path.read_text(encoding='utf-8')) if progress_path.is_file() else {}
    except (OSError, json.JSONDecodeError):
        progress = {}
    recorded_current = 0
    try:
        recorded_current = int(progress.get('current_chapter', 0) or 0)
    except (TypeError, ValueError):
        recorded_current = 0
    max_written = chapters[-1][0] if chapters else 0
    target = args.chapter if args.chapter is not None else max(recorded_current, max_written) + 1
    if target < 1:
        target = 1

    slices = slice_entries(root)
    all_slice_numbers = {number for number, _ in slices}
    selected_slices = slices[-args.slices:] if args.slices > 0 else []
    written_numbers = [number for number, _ in chapters]
    recent_written = written_numbers[-args.slices:] if args.slices > 0 else []
    missing_slices = [number for number in recent_written if number not in all_slice_numbers]

    lines: list[str] = []
    lines.append(f'# 第 {target} 章写作上下文包')
    lines.append('')
    lines.append(
        f'> 生成时间：{datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}；'
        '由 `.novel/scripts/build_context.py` 生成。先读本文件；缺失或存疑的细节再回原始文件核对，'
        '涉及文风与时间线仍需按 `novel-writing` 1.2 精读前 5 章正文。'
    )
    lines.append('')
    lines.append('## 基本配置')
    if config:
        for key in ('title', 'genre', 'platform', 'stage', 'target_words', 'chapter_words', 'daily_target', 'anchor_date'):
            if config.get(key):
                lines.append(f'- {key}: {config[key]}')
    else:
        lines.append('- 未找到 `.novel/config.yaml`；可运行 `.novel/scripts/init_workspace.py` 补全缺失骨架。')
    lines.append('')

    lines.append(f'## 本章细纲（ch{target:02d}）')
    beat = find_beat_sheet(root, target)
    if beat is not None:
        body = read_text(beat)
        lines.append(clip(body, 12000, str(beat.relative_to(root))) if body else f'- {beat.relative_to(root)} 为空')
    else:
        lines.append(f'- 未找到 `.novel/outline/细纲/ch{target:02d}-细纲.md`；先加载 `novel-outline` 补细纲。')
    lines.append('')

    lines.append('## 最近章节切片')
    if selected_slices:
        for number, path in selected_slices:
            body = read_text(path)
            lines.append(f'### ch{number:02d}（{path.name}）')
            lines.append(clip(body, 4000, str(path.relative_to(root))) if body else '（空文件）')
            lines.append('')
    else:
        lines.append('- 还没有章节切片。写前请按 `novel-writing` 1.1 用正文补读，或先补 `.novel/progress/slices/`。')
        lines.append('')
    if missing_slices:
        lines.append('- 缺失切片的已写章节：' + '、'.join(f'ch{number:02d}' for number in missing_slices))
        lines.append('')

    lines.append('## 追踪文件')
    tracking_files = ['上下文.md', '角色状态.md', '时间线.md', '伏笔.md', '知情边界.md', '逻辑矩阵.md']
    for name in tracking_files:
        path = root / '.novel' / 'tracking' / name
        body = read_text(path)
        lines.append(f'### {name}')
        if body is None:
            lines.append('- 未找到。')
        else:
            lines.append(clip(body, 4000, str(path.relative_to(root))) if body.strip() else '（空）')
        lines.append('')

    lines.append('## 活跃伏笔')
    hooks = active_hooks(root)
    if hooks is None:
        lines.append('- 未找到或无法解析 `.novel/tracking/hooks.json`。')
    elif not hooks:
        lines.append('- 没有未回收的伏笔记录。')
    else:
        for hook in hooks[:40]:
            payoff = hook.get('chapter_payoff')
            due = '（到点/逾期）' if isinstance(payoff, int) and payoff <= target else ''
            lines.append(
                f"- [{hook.get('id', '?')}] {hook.get('type', '')}：{hook.get('description', '')}"
                f"（埋设 ch{hook.get('chapter_set', '?')}，计划回收 ch{payoff if payoff is not None else '?'}，"
                f"状态 {hook.get('status', '?')}，优先级 {hook.get('priority', '?')}）{due}"
            )
    lines.append('')

    logic_state = root / '.novel' / 'tracking' / 'logic-state.json'
    if logic_state.is_file():
        body = read_text(logic_state)
        lines.append('## 冻结逻辑状态（logic-state.json）')
        lines.append(clip(body, 4000, str(logic_state.relative_to(root))) if body else '（空）')
        lines.append('')

    lines.append('## 按需查阅的文件（不要全部读）')
    lines.append('- 角色：' + ('、'.join(list_markdown(root, 'characters', 24)) or '（暂无 md 档案）'))
    lines.append('- 世界观：' + ('、'.join(list_markdown(root, 'worldbuilding', 24)) or '（暂无 md 档案）'))
    lines.append('- 知识库：' + ('、'.join(list_markdown(root, 'knowledge', 24)) or '（暂无 md 档案）'))
    lines.append('')

    output = root / '.novel' / 'progress' / 'context' / f'ch{target:02d}-context.md'
    output.parent.mkdir(parents=True, exist_ok=True)
    text = '\n'.join(lines).rstrip() + '\n'
    output.write_text(text, encoding='utf-8')
    print(f'已生成第 {target} 章上下文包：{output}（{len(text)} 字符）')
    if missing_slices:
        print('提示：这些已写章节还没有切片：' + '、'.join(f'ch{number:02d}' for number in missing_slices))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
