#!/usr/bin/env python3
"""Import an existing TXT novel into chapters/ by detecting chapter headings.

Usage:
    python3 import_txt.py book.txt --root . --dry-run
    python3 import_txt.py book.txt --root . --vol-name 旧稿

Recognised headings: 第N章/回/节 ... (Arabic or Chinese numerals), Chapter N ...
Creates chapters/vol{N}-{卷名}/ch{NN}-{标题}.md with a small frontmatter.
Never overwrites existing files. Does not touch progress.json; run
novel_status.py afterwards and sync progress with novel-progress.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CJK = re.compile(r'[\u4e00-\u9fff]')
HEADING = re.compile(
    r'^\s*(第\s*[0-9零一二三四五六七八九十百千万两〇]+\s*[章回节][^\n]{0,40}|Chapter\s+\d+[^\n]{0,40})\s*$'
)
NUM = r'([0-9零一二三四五六七八九十百千万两〇]+)'
CHAPTER_NUM = re.compile(r'第\s*' + NUM + r'\s*[章回节]')
CN_DIGITS = {'零': 0, '〇': 0, '一': 1, '二': 2, '两': 2, '三': 3, '四': 4, '五': 5,
             '六': 6, '七': 7, '八': 8, '九': 9}
CN_UNITS = {'十': 10, '百': 100, '千': 1000}


def cn_to_int(s: str) -> int:
    s = s.strip()
    if s.isdigit():
        return int(s)
    total = section = num = 0
    for ch in s:
        if ch in CN_DIGITS:
            num = CN_DIGITS[ch]
        elif ch in CN_UNITS:
            unit = CN_UNITS[ch]
            if num == 0 and unit == 10:
                num = 1
            section += num * unit
            num = 0
        elif ch == '万':
            section = (section + num) * 10000
            total += section
            section = num = 0
    return total + section + num


def sanitize(name: str, limit: int = 30) -> str:
    name = re.sub(r'[\\/:*?"<>|\r\n\t]', '', name).strip(' .　')
    name = re.sub(r'\s+', ' ', name)
    return (name[:limit].strip() or '未命名')


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    for enc in ('utf-8-sig', 'utf-8', 'gb18030', 'big5'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode('utf-8', errors='replace')


def split_chapters(text: str):
    lines = text.splitlines()
    headings = [i for i, line in enumerate(lines) if HEADING.match(line)]
    if not headings:
        body = text.strip()
        return [{'number': 1, 'title': '全文', 'body': body}], text
    preface = '\n'.join(lines[:headings[0]]).strip()
    chapters = []
    for idx, start in enumerate(headings):
        end = headings[idx + 1] if idx + 1 < len(headings) else len(lines)
        heading = lines[start].strip()
        body = '\n'.join(lines[start + 1:end]).strip()
        m = CHAPTER_NUM.search(heading)
        if m:
            number = cn_to_int(m.group(1))
        else:
            nm = re.search(r'Chapter\s+(\d+)', heading, re.I)
            number = int(nm.group(1)) if nm else len(chapters) + 1
        title = heading
        if m:
            title = heading[m.end():].strip(' :：、.　') or heading
        chapters.append({'number': number or len(chapters) + 1, 'title': title, 'heading': heading, 'body': body})
    return chapters, preface


def next_volume_dir(root: Path, vol_name: str) -> tuple[int, str]:
    base = root / 'chapters'
    want = sanitize(vol_name, 20)
    existing = []
    if base.is_dir():
        for d in base.iterdir():
            if d.is_dir():
                m = re.match(r'^vol(\d+)-(.+)$', d.name)
                if m:
                    existing.append((int(m.group(1)), d.name, m.group(2)))
    for n, name, suffix in existing:
        if suffix == want:
            return n, name  # 复用同名卷：已存在的章节会跳过，重复导入不会变成新卷
    n = max([item[0] for item in existing], default=0) + 1
    return n, f'vol{n}-{want}'


def main() -> int:
    parser = argparse.ArgumentParser(description='导入 TXT 小说，按章节标题拆分到 chapters/')
    parser.add_argument('txt', help='TXT 文件路径')
    parser.add_argument('--root', default='.', help='项目根目录，默认当前目录')
    parser.add_argument('--vol-name', default='导入', help='新卷的卷名（默认：导入）')
    parser.add_argument('--dry-run', action='store_true', help='只预览，不写文件')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    args = parser.parse_args()

    src = Path(args.txt).expanduser()
    if not src.is_file():
        print(f'找不到文件：{src}', file=sys.stderr)
        return 2
    root = Path(args.root).expanduser().resolve()
    (root / 'chapters').mkdir(parents=True, exist_ok=True)

    text = read_text(src)
    chapters, preface = split_chapters(text)
    if not chapters:
        print('没有可导入的内容。', file=sys.stderr)
        return 1

    vol_no, vol_dirname = next_volume_dir(root, args.vol_name)
    out_dir = root / 'chapters' / vol_dirname
    used_numbers: set[int] = set()
    plan = []
    for ch in chapters:
        number = ch['number']
        if number in used_numbers:
            number = max(used_numbers) + 1
        used_numbers.add(number)
        title = ch['title']
        filename = f"ch{number:02d}-{sanitize(title)}.md"
        chars = len(CJK.findall(ch['body']))
        plan.append({
            'number': number,
            'title': ch['title'],
            'file': str((out_dir / filename).relative_to(root)),
            'chars': chars,
            'exists': (out_dir / filename).exists(),
        })

    if args.dry_run:
        if args.json:
            print(json.dumps({'txt': str(src), 'volume': vol_dirname, 'chapters': plan,
                              'preface_chars': len(CJK.findall(preface))}, ensure_ascii=False, indent=2))
            return 0
        print(f'TXT：{src}（{len(text)} 字符）')
        print(f"将创建：chapters/{vol_dirname}/ ，共 {len(plan)} 章")
        for p in plan[:20]:
            print(f"  {p['file']}（{p['chars']} 字）{' [已存在，将跳过]' if p['exists'] else ''}")
        if len(plan) > 20:
            print(f'  …其余 {len(plan) - 20} 章')
        if preface.strip():
            print(f'前言部分 {len(CJK.findall(preface))} 字，将被忽略（如需保留请手动放到序章）。')
        print('预览完成，未写入任何文件。')
        return 0

    out_dir.mkdir(parents=True, exist_ok=True)
    written = skipped = 0
    for p, ch in zip(plan, chapters):
        target = root / p['file']
        if target.exists():
            skipped += 1
            continue
        fm = '---\n' + f'title: {json.dumps(ch["title"], ensure_ascii=False)}\n' + \
             'status: draft\n' + f'word_count: {p["chars"]}\n' + '---\n\n'
        target.write_text(fm + ch['body'].rstrip() + '\n', encoding='utf-8')
        written += 1

    if preface.strip():
        note_dir = root / '.novel' / 'import'
        note_dir.mkdir(parents=True, exist_ok=True)
        note_path = note_dir / f'{sanitize(src.stem, 40)}-preface.md'
        if not note_path.exists():
            note_path.write_text(preface.rstrip() + '\n', encoding='utf-8')

    if args.json:
        print(json.dumps({'txt': str(src), 'volume': vol_dirname, 'written': written, 'skipped': skipped,
                          'chapters': plan}, ensure_ascii=False, indent=2))
    else:
        print(f'已导入到 chapters/{vol_dirname}/：写入 {written} 章，跳过 {skipped} 章（已存在）。')
        print('下一步：运行 python3 .novel/scripts/novel_status.py 查看差异，再按 novel-progress 同步 progress.json 与切片。')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
