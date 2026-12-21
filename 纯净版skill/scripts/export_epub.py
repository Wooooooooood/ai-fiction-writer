#!/usr/bin/env python3
"""Export chapters/ to a simple EPUB 3 file (stdlib only).

Usage:
    python3 export_epub.py --root . --out dist/我的书.epub --title "书名" --author "作者"

Reads chapters/**/chNN-*.md in numeric order, strips frontmatter and HTML
comments, converts paragraphs/headings to XHTML, and writes an EPUB 3 archive
that also includes a toc.ncx for older readers.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

FRONTMATTER = re.compile(r'^---\r?\n(.*?)\r?\n---\r?\n?', re.S)
COMMENT = re.compile(r'<!--.*?-->', re.S)
CHAPTER = re.compile(r'^ch(\d+)(?:[-_ ].*)?$', re.I)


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


def inline(line: str) -> str:
    esc = html.escape(line, quote=False)
    esc = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', esc)
    esc = re.sub(r'(?<!\*)\*(?!\s)(.+?)(?<!\s)\*(?!\*)', r'<em>\1</em>', esc)
    return esc


def to_xhtml_sections(body: str) -> str:
    parts = []
    for raw in body.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith('#'):
            level = len(line) - len(line.lstrip('#'))
            text = line[level:].strip()
            level = min(max(level, 2), 4)
            parts.append(f'<h{level}>{inline(text)}</h{level}>')
        elif line.startswith('>'):
            parts.append(f'<blockquote><p>{inline(line.lstrip("> ").strip())}</p></blockquote>')
        elif line in ('---', '***'):
            parts.append('<hr/>')
        else:
            parts.append(f'<p>{inline(line)}</p>')
    return '\n'.join(parts)


def collect_chapters(root: Path):
    folder = root / 'chapters'
    items = []
    if not folder.is_dir():
        return items
    for path in sorted(folder.rglob('*.md')):
        m = CHAPTER.match(path.stem)
        if not m:
            continue
        text = path.read_text(encoding='utf-8', errors='replace')
        fm = FRONTMATTER.match(text)
        fields = parse_simple_yaml(fm.group(1)) if fm else {}
        body = text[fm.end():] if fm else text
        body = COMMENT.sub('', body)
        title = fields.get('title') or re.sub(r'^ch\d+[-_ ]*', '', path.stem, flags=re.I)
        items.append({'number': int(m.group(1)), 'title': title, 'body': body.strip(), 'path': str(path)})
    items.sort(key=lambda x: (x['number'], x['path']))
    return items


def build_epub(root: Path, out: Path, title: str, author: str, lang: str) -> dict:
    chapters = collect_chapters(root)
    if not chapters:
        raise SystemExit('chapters/ 下没有找到 chNN-*.md 章节文件')
    book_id = 'urn:uuid:' + datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S') + '-afw'
    css = (
        'body{font-family:serif;line-height:1.7;margin:1.2em;}'
        'h1,h2,h3{font-family:sans-serif;}'
        'p{text-indent:2em;margin:0.6em 0;}'
        'blockquote{margin:0.8em 2em;color:#555;}'
    )
    nav_items = []
    spine = []
    manifest_items = []
    for idx, ch in enumerate(chapters, 1):
        fname = f'text/ch{idx:03d}.xhtml'
        xhtml = (
            '<?xml version="1.0" encoding="utf-8"?>\n'
            '<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="' + html.escape(lang) + '">\n'
            '<head><meta charset="utf-8"/><title>' + html.escape(ch['title']) + '</title>'
            '<link rel="stylesheet" type="text/css" href="../style.css"/></head>\n'
            '<body><section epub:type="chapter">\n'
            f'<h1>{html.escape(ch["title"])}</h1>\n'
            f'{to_xhtml_sections(ch["body"])}\n'
            '</section></body></html>\n'
        )
        manifest_items.append(f'<item id="ch{idx:03d}" href="{fname}" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="ch{idx:03d}"/>')
        nav_items.append(f'<li><a href="{fname}">{html.escape(ch["title"])}</a></li>')
        ch['_fname'] = fname
        ch['_xml'] = xhtml

    manifest = '\n'.join([
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '<item id="css" href="style.css" media-type="text/css"/>',
        *manifest_items,
    ])
    opf = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid">\n'
        '  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f'    <dc:identifier id="bookid">{book_id}</dc:identifier>\n'
        f'    <dc:title>{html.escape(title)}</dc:title>\n'
        f'    <dc:creator>{html.escape(author)}</dc:creator>\n'
        f'    <dc:language>{html.escape(lang)}</dc:language>\n'
        '    <meta property="dcterms:modified">' + datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') + '</meta>\n'
        '  </metadata>\n'
        '  <manifest>\n' + manifest + '\n  </manifest>\n'
        '  <spine toc="ncx">\n' + '\n'.join('    ' + s for s in spine) + '\n  </spine>\n'
        '</package>\n'
    )
    nav = (
        '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="' + html.escape(lang) + '">\n'
        '<head><meta charset="utf-8"/><title>目录</title></head>\n<body>\n'
        '<nav epub:type="toc" id="toc"><h1>目录</h1>\n<ol>\n' + '\n'.join(nav_items) + '\n</ol>\n</nav>\n</body></html>\n'
    )
    nav_points = '\n'.join(
        f'    <navPoint id="np{idx}" playOrder="{idx}"><navLabel><text>{html.escape(ch["title"])}</text></navLabel>'
        f'<content src="{ch["_fname"]}"/></navPoint>'
        for idx, ch in enumerate(chapters, 1)
    )
    ncx = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">\n'
        f'  <head><meta name="dtb:uid" content="{book_id}"/><meta name="dtb:depth" content="1"/></head>\n'
        f'  <docTitle><text>{html.escape(title)}</text></docTitle>\n'
        '  <navMap>\n' + nav_points + '\n  </navMap>\n</ncx>\n'
    )
    container = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">\n'
        '  <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>\n'
        '</container>\n'
    )

    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml', container, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/content.opf', opf, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/nav.xhtml', nav, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/toc.ncx', ncx, compress_type=zipfile.ZIP_DEFLATED)
        z.writestr('OEBPS/style.css', css, compress_type=zipfile.ZIP_DEFLATED)
        for ch in chapters:
            z.writestr('OEBPS/' + ch['_fname'], ch['_xml'], compress_type=zipfile.ZIP_DEFLATED)
    return {'out': str(out), 'chapters': len(chapters), 'title': title}


def main() -> int:
    parser = argparse.ArgumentParser(description='导出 chapters/ 为 EPUB 3')
    parser.add_argument('--root', default='.', help='项目根目录，默认当前目录')
    parser.add_argument('--out', default='', help='输出文件路径（默认 dist/<书名>.epub）')
    parser.add_argument('--title', default='', help='书名（默认读 .novel/config.yaml 或文件夹名）')
    parser.add_argument('--author', default='', help='作者')
    parser.add_argument('--lang', default='zh-CN', help='语言（默认 zh-CN）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    title = args.title
    if not title:
        cfg = root / '.novel' / 'config.yaml'
        if cfg.is_file():
            m = re.search(r'^title:\s*["\']?(.+?)["\']?\s*$', cfg.read_text(encoding='utf-8', errors='replace'), re.M)
            if m and m.group(1).strip() not in ('', '未命名'):
                title = m.group(1).strip()
        title = title or root.name
    out = Path(args.out) if args.out else (root / 'dist' / f'{title}.epub')
    if not out.is_absolute():
        out = (root / out).resolve()
    result = build_epub(root, out, title, args.author, args.lang)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"已导出 EPUB：{result['out']}（{result['chapters']} 章）")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
