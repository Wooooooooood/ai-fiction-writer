#!/usr/bin/env python3
"""Point-in-time review: what did the story look like as of chapter N?

Usage:
    python3 snapshot_at.py --chapter 12 [--root DIR] [--json]
    python3 snapshot_at.py --chapter 12 --write [--force]   # archive a snapshot at chapter end
    python3 snapshot_at.py --list

Read-only unless --write. Without an archived snapshot (see --write) the view is
rebuilt from structured records (progress.json, hooks/debts, chapter slices);
character state / knowledge boundary can only be restored from an archive.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

CJK = re.compile(r'[\u4e00-\u9fff]')
FRONTMATTER = re.compile(r'^---\r?\n.*?\r?\n---\r?\n?', re.S)
COMMENT = re.compile(r'<!--.*?-->', re.S)
RESOLVED = {'resolved', 'done', 'closed', '已回收', '完成'}
ABANDONED = {'abandoned', 'dropped', '已弃用', '放弃'}
TRACKING_FILES = ['角色状态.md', '知情边界.md', '时间线.md', '伏笔.md', '上下文.md']


def read_json(path: Path):
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return None


def parse_frontmatter(text: str) -> dict:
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


def scan_disk_chapters(root: Path) -> dict[int, dict]:
    out: dict[int, dict] = {}
    folder = root / 'chapters'
    if not folder.is_dir():
        return out
    for path in sorted(folder.rglob('*.md')):
        m = re.match(r'^ch(\d+)(?:[-_ ].*)?$', path.stem, re.I)
        if not m:
            continue
        text = path.read_text(encoding='utf-8', errors='replace')
        fm = FRONTMATTER.match(text)
        fields = parse_frontmatter(fm.group(0)) if fm else {}
        title = fields.get('title') or None
        body = text[fm.end():] if fm else text
        body = COMMENT.sub('', body)
        chars = len(CJK.findall(body))
        wc = fields.get('word_count')
        try:
            wc_val = int(wc) if wc is not None and str(wc).strip().lstrip('-').isdigit() else None
        except (TypeError, ValueError):
            wc_val = None
        out[int(m.group(1))] = {
            'number': int(m.group(1)),
            'title': title or re.sub(r'^ch\d+[-_ ]*', '', path.stem, flags=re.I),
            'status': fields.get('status', ''),
            'word_count': wc_val if wc_val is not None else chars,
            'story_date': fields.get('story_date', ''),
            'chars': chars,
            'path': str(path.relative_to(root)),
        }
    return out


def chapter_records(root: Path) -> dict[int, dict]:
    """Merge progress.json chapter entries over disk scan."""
    disk = scan_disk_chapters(root)
    progress = read_json(root / '.novel' / 'progress' / 'progress.json') or {}
    records: dict[int, dict] = {n: dict(v) for n, v in disk.items()}
    volumes = progress.get('volumes', []) if isinstance(progress, dict) else []
    for volume in volumes if isinstance(volumes, list) else []:
        if not isinstance(volume, dict):
            continue
        for item in volume.get('chapters', []) if isinstance(volume.get('chapters'), list) else []:
            if not isinstance(item, dict):
                continue
            m = re.search(r'ch0*(\d+)', str(item.get('file', '')), re.I)
            if not m:
                continue
            n = int(m.group(1))
            rec = records.setdefault(n, {'number': n})
            rec['title'] = item.get('title') or rec.get('title') or ''
            rec['status'] = item.get('status', rec.get('status', ''))
            rec['word_count'] = item.get('word_count', rec.get('chars'))
            rec['story_date'] = item.get('story_date') or rec.get('story_date') or ''
    return records


def hooks_view(root: Path, chapter: int) -> dict:
    data = read_json(root / '.novel' / 'tracking' / 'hooks.json')
    hooks = data.get('hooks', []) if isinstance(data, dict) and isinstance(data.get('hooks'), list) else []
    debts = data.get('debts', []) if isinstance(data, dict) and isinstance(data.get('debts'), list) else []
    active, resolved_by, overdue, abandoned = [], [], [], []
    for h in hooks:
        if not isinstance(h, dict):
            continue
        try:
            set_no = int(h.get('chapter_set')) if h.get('chapter_set') is not None else None
        except (TypeError, ValueError):
            set_no = None
        if set_no is None or set_no > chapter:
            continue
        status = str(h.get('status', '')).lower()
        payoff = h.get('chapter_payoff')
        payoff_no = int(payoff) if isinstance(payoff, (int, float)) or (isinstance(payoff, str) and payoff.isdigit()) else None
        if status in RESOLVED and (payoff_no is None or payoff_no <= chapter):
            resolved_by.append(h)
            continue
        if status in ABANDONED:
            abandoned.append(h)
            continue
        active.append(h)
        try:
            due = int(h.get('expected_payoff_chapter')) if h.get('expected_payoff_chapter') is not None else (payoff_no if payoff_no is not None else None)
        except (TypeError, ValueError):
            due = payoff_no
        if due is not None and due <= chapter:
            overdue.append(h)
    open_debts, paid_by = [], []
    for d in debts:
        if not isinstance(d, dict):
            continue
        try:
            ch = int(d.get('chapter'))
        except (TypeError, ValueError):
            continue
        if ch > chapter:
            continue
        paid = str(d.get('status', '')).lower() == 'paid'
        paid_in = d.get('paid_in_chapter')
        try:
            paid_in = int(paid_in) if paid_in is not None else None
        except (TypeError, ValueError):
            paid_in = None
        if paid and (paid_in is None or paid_in <= chapter):
            paid_by.append(d)
        else:
            open_debts.append(d)
    return {
        'active': active,
        'resolved_by': resolved_by,
        'abandoned': abandoned,
        'overdue': overdue,
        'open_debts': open_debts,
        'paid_by': paid_by,
    }


def slices_view(root: Path, chapter: int) -> list[str]:
    folder = root / '.novel' / 'progress' / 'slices'
    if not folder.is_dir():
        return []
    out = []
    for path in sorted(folder.glob('*.md')):
        m = re.search(r'ch0*(\d+)', path.name, re.I)
        if m and int(m.group(1)) <= chapter:
            out.append(path.name)
    return out


def fmt_hook(h: dict) -> str:
    due = h.get('expected_payoff_chapter')
    parts = [f"[{h.get('id', '?')}] {h.get('description', '')}"]
    parts.append(f"埋设 ch{h.get('chapter_set', '?')}")
    if due is not None:
        parts.append(f"预期回收 ch{due}")
    parts.append(f"状态 {h.get('status', '?')}")
    if h.get('priority'):
        parts.append(f"优先级 {h.get('priority')}")
    return '（' + '，'.join(parts) + '）'


def build_view(root: Path, chapter: int) -> dict:
    records = chapter_records(root)
    chapters = [records[n] for n in sorted(records) if n <= chapter]
    view = hooks_view(root, chapter)
    slices = slices_view(root, chapter)
    archived = root / '.novel' / 'tracking' / 'snapshots' / f'ch{chapter:02d}.md'
    return {
        'chapter': chapter,
        'chapters': chapters,
        'hooks': view,
        'slices': slices,
        'archived': archived.is_file(),
        'archived_path': str(archived) if archived.is_file() else None,
    }


def render_reconstructed(root: Path, view: dict) -> str:
    n = view['chapter']
    lines = [f'# 第 {n} 章时点回看（截至第 {n} 章结束）', '']
    lines.append('> 本页依据结构化记录重建：progress.json、hooks.json（伏笔与欠账）、切片清单。')
    lines.append('> 角色状态、知情边界原文需在每章收尾用 `snapshot_at.py --chapter N --write` 存档后才能回看。')
    lines.append('')
    lines.append(f'## 已写章节（≤ 第 {n} 章）')
    if view['chapters']:
        for c in view['chapters']:
            lines.append(f"- 第 {c.get('number')} 章《{c.get('title', '')}》[{c.get('status') or '未标状态'}]"
                         + (f" · {c.get('word_count') or c.get('chars')} 字" if (c.get('word_count') or c.get('chars')) else '')
                         + (f" · 故事日期 {c.get('story_date')}" if c.get('story_date') else ''))
    else:
        lines.append('- （没有找到记录）')
    lines.append('')
    h = view['hooks']
    lines.append(f'## 当时活跃的伏笔（第 {n} 章末）')
    if h['active']:
        for item in h['active']:
            lines.append('- ' + fmt_hook(item))
    else:
        lines.append('- 无')
    if h['overdue']:
        lines.append('')
        lines.append('### 已到预期回收章但未回收')
        for item in h['overdue']:
            lines.append('- ' + fmt_hook(item))
    lines.append('')
    lines.append('## 当时未还的读者欠账')
    if h['open_debts']:
        for d in h['open_debts']:
            lines.append(f"- ch{d.get('chapter', '?')}：{d.get('promise', '')}（{d.get('type', '')}）")
    else:
        lines.append('- 无')
    if view['slices']:
        lines.append('')
        lines.append('## 可用章节切片')
        lines.append('- ' + '、'.join(view['slices']))
    return '\n'.join(lines) + '\n'


def build_archive(root: Path, chapter: int, view: dict) -> str:
    now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    body = [f'# 第 {chapter} 章时点快照', '', f'> 存档时间：{now}。此为第 {chapter} 章收尾时的状态存档，用于回看，不随后的修改自动变化。', '']
    body.append(render_reconstructed(root, view).split('\n', 1)[1].strip())
    tracking = root / '.novel' / 'tracking'
    for name in TRACKING_FILES:
        path = tracking / name
        if path.is_file():
            text = path.read_text(encoding='utf-8', errors='replace').strip()
            if text:
                body.append('')
                body.append(f'## 存档 · {name}')
                body.append('')
                body.append(text)
    return '\n'.join(body) + '\n'


def main() -> int:
    parser = argparse.ArgumentParser(description='回看第 N 章时的故事状态')
    parser.add_argument('--chapter', type=int, help='章节号 N')
    parser.add_argument('--root', default='.', help='项目根目录，默认当前目录')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--write', action='store_true', help='把第 N 章时点存档写入 .novel/tracking/snapshots/chNN.md')
    parser.add_argument('--force', action='store_true', help='--write 时覆盖已存在的存档')
    parser.add_argument('--list', action='store_true', help='列出已存档的章节快照')
    args = parser.parse_args()
    root = Path(args.root).expanduser().resolve()
    snap_dir = root / '.novel' / 'tracking' / 'snapshots'

    if args.list:
        items = sorted(snap_dir.glob('ch*.md')) if snap_dir.is_dir() else []
        if not items:
            print('还没有存档快照。每章收尾运行：python3 .novel/scripts/snapshot_at.py --chapter N --write')
            return 0
        for p in items:
            print(p.name)
        return 0

    if args.chapter is None:
        parser.error('需要 --chapter N 或 --list')
    if args.chapter < 0:
        parser.error('章节号不能为负')
    chapter = args.chapter
    view = build_view(root, chapter)

    if args.write:
        snap_dir.mkdir(parents=True, exist_ok=True)
        target = snap_dir / f'ch{chapter:02d}.md'
        if target.exists() and not args.force:
            print(f'存档已存在：{target}（如需覆盖请加 --force）')
            return 1
        target.write_text(build_archive(root, chapter, view), encoding='utf-8')
        print(f'已存档：{target}')
        return 0

    if args.json:
        print(json.dumps(view, ensure_ascii=False, indent=2, default=str))
        return 0

    archived_text = None
    if view['archived_path']:
        archived_text = Path(view['archived_path']).read_text(encoding='utf-8', errors='replace')

    if archived_text is not None:
        print(archived_text.rstrip())
        print()
        print('（以上为存档快照原文。结构化回看可用 --json。）')
    else:
        print(render_reconstructed(root, view).rstrip())
        print()
        print('提示：本章还没有存档快照，角色状态与知情边界无法还原；从下一章起在章末用 --write 存档。')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
