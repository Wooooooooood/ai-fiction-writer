#!/usr/bin/env python3
"""One-glance status and consistency check for an ai-fiction-writer workspace.

Usage:
    python3 novel_status.py [--json] [--root DIR]

Read-only: scans chapters/ and .novel/ and reports progress, word-count
mismatches, hooks due, missing slices/beat sheets, and suggested next steps.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

CJK = re.compile(r'[\u4e00-\u9fff]')
FRONTMATTER = re.compile(r'^---\r?\n(.*?)\r?\n---\r?\n?', re.S)
COMMENT = re.compile(r'<!--.*?-->', re.S)
DONE_HOOKS = {'resolved', 'done', 'closed', '已回收', '完成'}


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


def read_json(path: Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None


def scan_chapters(root: Path) -> list[dict]:
    entries = []
    folder = root / 'chapters'
    if not folder.is_dir():
        return entries
    for path in sorted(folder.rglob('*.md')):
        m = re.match(r'^ch(\d+)(?:[-_ ].*)?$', path.stem, re.I)
        if not m:
            continue
        try:
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        fm = FRONTMATTER.match(text)
        fields = parse_simple_yaml(fm.group(1)) if fm else {}
        body = text[fm.end():] if fm else text
        body = COMMENT.sub('', body)
        title = fields.get('title') or re.sub(r'^ch\d+[-_ ]*', '', path.stem, flags=re.I) or path.stem
        entries.append({
            'number': int(m.group(1)),
            'path': path,
            'title': title,
            'status': fields.get('status'),
            'chars': len(CJK.findall(body)),
        })
    entries.sort(key=lambda item: (item['number'], str(item['path'])))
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


def slice_numbers(root: Path) -> set[int]:
    folder = root / '.novel' / 'progress' / 'slices'
    numbers: set[int] = set()
    if folder.is_dir():
        for path in folder.glob('*.md'):
            m = re.search(r'ch0*(\d+)', path.name, re.I)
            if m:
                numbers.add(int(m.group(1)))
    return numbers


def main() -> int:
    parser = argparse.ArgumentParser(description='查看 ai-fiction-writer 项目状态与一致性问题')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default='.', help='项目根目录，默认当前目录')
    args = parser.parse_args()
    root = Path(args.root).expanduser().resolve()

    config_path = root / '.novel' / 'config.yaml'
    config = parse_simple_yaml(config_path.read_text(encoding='utf-8')) if config_path.is_file() else {}
    chapters = scan_chapters(root)
    progress = read_json(root / '.novel' / 'progress' / 'progress.json') or {}
    recorded: dict[int, dict] = {}
    if isinstance(progress, dict):
        for volume in progress.get('volumes', []) if isinstance(progress.get('volumes'), list) else []:
            if not isinstance(volume, dict):
                continue
            for item in volume.get('chapters', []) if isinstance(volume.get('chapters'), list) else []:
                if not isinstance(item, dict):
                    continue
                m = re.search(r'ch0*(\d+)', str(item.get('file', '')), re.I)
                if m:
                    recorded[int(m.group(1))] = item

    scanned_total = sum(item['chars'] for item in chapters)
    recorded_total = progress.get('total_words') if isinstance(progress, dict) else None
    if not isinstance(recorded_total, int):
        recorded_total = sum(int(item.get('word_count', 0) or 0) for item in recorded.values())
    try:
        recorded_current = int(progress.get('current_chapter', 0) or 0) if isinstance(progress, dict) else 0
    except (TypeError, ValueError):
        recorded_current = 0
    max_written = chapters[-1]['number'] if chapters else 0
    next_chapter = max(max_written, recorded_current) + 1
    next_beat = find_beat_sheet(root, next_chapter) is not None
    outline_exists = (root / '.novel' / 'outline' / 'outline.md').is_file()

    mismatches = []
    for item in chapters:
        entry = recorded.get(item['number'])
        if entry is None:
            mismatches.append({'chapter': item['number'], 'issue': 'missing-in-progress'})
        elif isinstance(entry.get('word_count'), int) and entry['word_count'] != item['chars']:
            mismatches.append({
                'chapter': item['number'],
                'issue': 'word-count',
                'recorded': entry['word_count'],
                'scanned': item['chars'],
            })

    hooks_data = read_json(root / '.novel' / 'tracking' / 'hooks.json')
    hooks = hooks_data.get('hooks', []) if isinstance(hooks_data, dict) and isinstance(hooks_data.get('hooks'), list) else []
    active_hooks = [
        hook for hook in hooks
        if isinstance(hook, dict) and str(hook.get('status', '')).lower() not in DONE_HOOKS
    ]
    due_hooks = [
        hook for hook in active_hooks
        if isinstance(hook.get('chapter_payoff'), int) and hook['chapter_payoff'] <= next_chapter
    ]

    have_slices = slice_numbers(root)
    recent_written = [item['number'] for item in chapters][-10:]
    missing_slices = [number for number in recent_written if number not in have_slices]

    issues: list[str] = []
    if not config_path.is_file():
        issues.append('缺少 .novel/config.yaml')
    if not (root / '.novel' / 'progress' / 'progress.json').is_file():
        issues.append('缺少 progress.json')
    if not outline_exists:
        issues.append('缺少大纲 outline.md')
    if not next_beat:
        issues.append(f'缺少第 {next_chapter} 章细纲')
    if mismatches:
        issues.append('progress.json 与正文字数/章节不一致')
    if missing_slices:
        issues.append('最近章节缺切片')

    steps: list[str] = []
    if not config_path.is_file() or not (root / '.novel' / 'progress' / 'progress.json').is_file():
        steps.append('运行 init_workspace.py 补全工作区骨架')
    if not outline_exists:
        steps.append('加载 novel-outline 写大纲')
    if not next_beat:
        steps.append(f'加载 novel-outline 补第 {next_chapter} 章细纲')
    if mismatches:
        steps.append('同步 progress.json 的 word_count/total_words（本脚本只读）')
    if due_hooks:
        steps.append('处理到点/逾期伏笔：' + '、'.join(str(hook.get('id', '?')) for hook in due_hooks[:6]))
    if missing_slices:
        steps.append('补最近章节切片（novel-progress）')
    if next_beat and not mismatches and not missing_slices and not due_hooks:
        steps.append(f'加载 novel-writing，先运行 build_context.py --chapter {next_chapter} 再写第 {next_chapter} 章')

    latest = chapters[-1] if chapters else None
    snapshot = {
        'project': {
            'title': config.get('title', ''),
            'genre': config.get('genre', ''),
            'platform': config.get('platform', ''),
            'stage': config.get('stage', ''),
        },
        'chapters': len(chapters),
        'total_chars': scanned_total,
        'recorded_total': recorded_total,
        'char_diff': scanned_total - recorded_total,
        'next_chapter': next_chapter,
        'next_beat': next_beat,
        'latest': None if latest is None else {
            'number': latest['number'],
            'title': latest['title'],
            'status': latest['status'] or (recorded.get(latest['number']) or {}).get('status') or '',
            'chars': latest['chars'],
        },
        'active_hooks': len(active_hooks),
        'due_hooks': [hook.get('id', '?') for hook in due_hooks],
        'missing_slices': missing_slices,
        'mismatches': mismatches,
        'issues': issues,
        'next_steps': steps,
    }
    if args.json:
        print(json.dumps(snapshot, ensure_ascii=False, indent=2))
        return 0

    print('ai-fiction-writer 状态')
    print(
        f"项目：{config.get('title') or '未命名'} ｜ 题材：{config.get('genre') or '未填'} ｜ "
        f"平台：{config.get('platform') or '未填'} ｜ 阶段：{config.get('stage') or '未设置'}"
    )
    print(f'正文：{len(chapters)} 章 / {scanned_total} 汉字')
    print(f'progress.json 记录：{recorded_total} 汉字（差 {scanned_total - recorded_total:+d}）')
    if latest is not None:
        status = latest['status'] or (recorded.get(latest['number']) or {}).get('status') or '未标状态'
        print(f"最近章节：第 {latest['number']} 章《{latest['title']}》[{status}] ｜ 下一章：第 {next_chapter} 章（细纲：{'有' if next_beat else '缺'}）")
    else:
        print(f"还没有正文 ｜ 下一章：第 {next_chapter} 章（细纲：{'有' if next_beat else '缺'}）")
    due = '无' if not due_hooks else '、'.join(str(hook.get('id', '?')) for hook in due_hooks)
    print(f'活跃伏笔：{len(active_hooks)} 个 ｜ 到点/逾期：{due}')
    if missing_slices:
        print('缺失切片：' + '、'.join(f'ch{number:02d}' for number in missing_slices))
    if issues:
        print('待处理：' + '；'.join(issues))
    print('下一步：')
    for index, step in enumerate(steps, 1):
        print(f'  {index}. {step}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
