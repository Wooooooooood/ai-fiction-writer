#!/usr/bin/env python3
"""Safely rename a character across a novel workspace.

Preview first (default). Only --apply writes files, and it always backs up the
originals under .novel/tracking/backups/rename-<old>-<timestamp>/ first.

Usage:
    python3 rename_character.py --old 林小满 --new 林小晚            # preview
    python3 rename_character.py --old 林小满 --new 林小晚 --apply    # backup + write
    python3 rename_character.py --old 林小满 --new 林小晚 --json
    python3 rename_character.py --old 林小满 --new 林小晚 --include-json --apply

Safety rules:
  - single-character names are refused for --apply unless --force-short (too easy to over-match)
  - excluded: .novel/scripts, .novel/tracking/snapshots, .novel/tracking/backups
  - JSON files (hooks.json, progress.json, ...) are reported but only changed with --include-json
  - file names containing the old name are reported for manual rename, never renamed automatically
"""
from __future__ import annotations

import argparse
import datetime
import json
import shutil
import sys
from pathlib import Path

EXCLUDED_DIRS = {
    '.git', 'node_modules', '__pycache__',
    '.novel/scripts', '.novel/tracking/snapshots', '.novel/tracking/backups',
}


def is_excluded(rel: Path) -> bool:
    parts = rel.as_posix()
    for ex in EXCLUDED_DIRS:
        if parts == ex or parts.startswith(ex + '/'):
            return True
    return False


def candidate_files(root: Path, include_json: bool) -> list[Path]:
    out = []
    for top in ('chapters', '.novel'):
        base = root / top
        if not base.is_dir():
            continue
        for path in sorted(base.rglob('*')):
            if not path.is_file():
                continue
            rel = path.relative_to(root)
            if is_excluded(rel):
                continue
            if path.suffix.lower() == '.md':
                out.append(path)
            elif include_json and path.suffix.lower() == '.json':
                out.append(path)
    return out


def scan(root: Path, old: str, include_json: bool):
    files = []
    total = 0
    for path in candidate_files(root, include_json):
        try:
            text = path.read_text(encoding='utf-8', errors='replace')
        except OSError:
            continue
        count = text.count(old)
        if count:
            samples = []
            for line_no, line in enumerate(text.splitlines(), 1):
                if old in line:
                    samples.append({'line': line_no, 'text': line.strip()[:120]})
                    if len(samples) >= 3:
                        break
            files.append({'path': str(path.relative_to(root)), 'count': count, 'samples': samples})
            total += count
    return files, total


def json_candidates(root: Path, old: str) -> list[dict]:
    """JSON files that mention the old name but were not included in replacement."""
    out = []
    for top in ('.novel/tracking', '.novel/progress', '.novel/skills'):
        base = root / top
        if not base.is_dir():
            continue
        for path in sorted(base.glob('*.json')):
            try:
                text = path.read_text(encoding='utf-8', errors='replace')
            except OSError:
                continue
            c = text.count(old)
            if c:
                out.append({'path': str(path.relative_to(root)), 'count': c})
    return out


def filename_candidates(root: Path, old: str) -> list[str]:
    out = []
    for top in ('chapters', '.novel'):
        base = root / top
        if not base.is_dir():
            continue
        for path in sorted(base.rglob('*')):
            if path.is_file() and old in path.stem and not is_excluded(path.relative_to(root)):
                out.append(str(path.relative_to(root)))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description='安全地重命名角色（先预览、备份，再替换）')
    parser.add_argument('--old', required=True, help='旧名字')
    parser.add_argument('--new', required=True, help='新名字')
    parser.add_argument('--root', default='.', help='项目根目录，默认当前目录')
    parser.add_argument('--apply', action='store_true', help='执行替换（默认只预览）')
    parser.add_argument('--force-short', action='store_true', help='允许替换单字名（需人工复核，危险）')
    parser.add_argument('--include-json', action='store_true', help='同时替换 .novel 下的 JSON 文件')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    args = parser.parse_args()

    old, new = args.old.strip(), args.new.strip()
    if not old or not new:
        parser.error('--old 和 --new 都不能为空')
    if old == new:
        parser.error('新旧名字相同，无需替换')

    root = Path(args.root).expanduser().resolve()
    if not (root / 'chapters').is_dir() and not (root / '.novel').is_dir():
        print(f'不像是小说工作区（缺少 chapters/ 与 .novel/）：{root}', file=sys.stderr)
        return 2

    files, total = scan(root, old, args.include_json)
    jsons = [] if args.include_json else json_candidates(root, old)
    fn_candidates = filename_candidates(root, old)

    if args.json:
        print(json.dumps({'old': old, 'new': new, 'total': total, 'files': files,
                          'json_untouched': jsons, 'filename_candidates': fn_candidates}, ensure_ascii=False, indent=2))
        return 0

    print(f'改名：{old} → {new}')
    print(f'将影响 {len(files)} 个文件，共 {total} 处：')
    for f in files:
        print(f"  {f['path']}  ×{f['count']}")
        for s in f['samples']:
            print(f"      L{s['line']}: {s['text']}")
    if not files:
        print('  （没有找到）')
    if fn_candidates:
        print('文件名含旧名（不会自动改名，请手动确认）：')
        for p in fn_candidates:
            print('  -', p)
    if jsons:
        print('JSON 中发现旧名（未自动替换；确认后加 --include-json）：')
        for j in jsons:
            print(f"  {j['path']}  ×{j['count']}")

    if not args.apply:
        print('\n预览完成，未改动任何文件。确认无误后加 --apply 执行（会先自动备份）。')
        return 0

    if len(old) < 2 and not args.force_short:
        print(f'\n拒绝执行：旧名「{old}」只有 1 个字，容易误伤。请人工确认后加 --force-short。', file=sys.stderr)
        return 3

    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    backup_dir = root / '.novel' / 'tracking' / 'backups' / f'rename-{old}-{stamp}'
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup_index = []
    for f in files:
        src = root / f['path']
        content = src.read_text(encoding='utf-8', errors='replace')
        dst = backup_dir / f['path']
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        src.write_text(content.replace(old, new), encoding='utf-8')
        backup_index.append(f['path'])
    (backup_dir / 'index.json').write_text(
        json.dumps({'old': old, 'new': new, 'files': backup_index, 'at': stamp}, ensure_ascii=False, indent=2),
        encoding='utf-8')
    print(f'\n已替换 {len(files)} 个文件。原文件备份在：{backup_dir}')
    print('提醒：同步检查文件名、progress.json 标题、hooks.json 描述与外部引用。')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
