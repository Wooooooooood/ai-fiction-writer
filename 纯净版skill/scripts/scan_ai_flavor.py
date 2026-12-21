#!/usr/bin/env python3
"""Locate AI-flavor candidate sentences in a chapter (sentence-level, read-only).

Rule packs are OFF by default. Enable them explicitly with --packs, or set
"enabled_packs" in .novel/skills/ai-flavor-rules.json.

Usage:
    python3 scan_ai_flavor.py chapters/vol1-开篇/ch01-开局.md --packs zh-slop-core,zh-fiction
    python3 scan_ai_flavor.py chapters/vol1-开篇/ch01-开局.md --packs all --json
    python3 scan_ai_flavor.py --list

This is a deterministic local hint list, not a quality verdict. A hit means
"this sentence is worth a look"; it does not have to be rewritten.
"""
from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from pathlib import Path

FRONTMATTER = re.compile(r'^---\r?\n.*?\r?\n---\r?\n?', re.S)
COMMENT = re.compile(r'<!--.*?-->', re.S)
SENTENCE_END = re.compile(r'[。！？!?…]+[”』」》）)"]*|[。！？!?…]+')

# Each rule: (id, regex, severity, suggestion)
# severity: P1 = 大概率是套路/直给，建议改；P2 = 可改可不改
PACKS = {
    'zh-slop-core': {
        'name': '中文 AI 常见表达',
        'desc': '翻译腔、情绪直给、模板化神态，AI 写中文最容易冒出来的表达。',
        'rules': [
            ('emotion-label', r'感到(一阵|一丝|一股|无比)?(愤怒|悲伤|喜悦|幸福|恐惧|绝望|失望|委屈|紧张|不安)', 'P1', '情绪直给：用动作、生理反应或细节替代'),
            ('emotion-label2', r'产生了?(一丝|一股|一种)?(好感|厌恶|怀疑|情愫|怜悯|敬意)', 'P1', '情绪直给：用行为与细节表现态度变化'),
            ('inner-ripple', r'(内心|心中)(涌起|泛起|升起)(一股|一阵|一丝)', 'P1', '内心独白式抒情：能删就删，或改成动作'),
            ('eyes-flash', r'眼中(闪过|闪过一丝|闪过一抹|闪过一丝丝?)(异色|精光|情绪|复杂|惊讶|愤怒|慌乱|杀意)', 'P1', '模板化眼神：换一个具体的动作或细节'),
            ('smirk', r'嘴角(微微|轻轻|缓缓)?(上扬|勾起|翘起|扯了扯|泛起)', 'P1', '模板化表情：写出这个表情独有的细节'),
            ('heart-jolt', r'心中(一凛|一惊|一暖|一沉|一动)', 'P1', '模板化心理：用外部动作带出'),
            ('meaningful', r'意味深长地(看|望|说|笑|道|点了点头)?', 'P1', '「意味深长」是万能副词：写清楚到底什么意思'),
            ('calmly', r'不动声色地', 'P1', '万能副词：换成可见的动作'),
            ('deep-breath', r'(深吸|深吸了)一口气', 'P1', '高频套路动作：偶尔用，连用即模板'),
            ('slowly', r'(缓缓|缓缓地)(开口|说道|道|睁开眼|点了点头|抬起头|站起身)', 'P1', '「缓缓」滥用：直接写动作'),
            ('air-frozen', r'空气(仿佛|似乎)?(凝固|安静下来|安静得|弥漫着(尴尬|紧张|沉重|压抑))', 'P1', '套话氛围：用在场者的具体反应替代'),
            ('time-frozen', r'时间(仿佛|似乎)?(静止|凝固)', 'P1', '套话：删或换成具体细节'),
            ('involuntary', r'不由自主地|下意识地|情不自禁地', 'P1', '万能副词：用动作本身表达不受控'),
            ('unbelievable', r'难以置信(地|的)?', 'P1', '直接贴标签：用细节让读者自己不信'),
            ('mixed-feelings', r'五味杂陈|心中五味杂陈|百感交集', 'P1', '概括性成语：展开成具体感受'),
            ('warm-current', r'一股暖流(涌上心头|流过|流过心田)', 'P1', '套路抒情：写具体的一句话/一个动作'),
            ('bitter-smile', r'(嘴角|脸上)(泛起|挂起|露出)(一丝|一抹)?(苦笑|笑意|微笑)', 'P1', '模板化笑容：细节化'),
            ('handsome-deep', r'(眼神|眼眸|目光)(深邃如海|深不见底|如深渊)', 'P1', '比喻套话：换新鲜的喻体'),
            ('all-of-it', r'这一切的一切', 'P2', '翻译腔赘词'),
            ('gears-of-fate', r'命运的齿轮(开始)?转动', 'P1', '解说式套话：删'),
            ('seems-to-say', r'(仿佛|似乎)在(诉说|诉说着|讲述)', 'P1', '拟人套话：删'),
            ('complex-gaze', r'(眼神|目光|眸子里)(泛起|流露出)(复杂的|难以言喻的)', 'P1', '「复杂的眼神」是空话：写具体'),
            ('suddenly', r'就在这时[，,]', 'P2', '叙事填充词：可直接切换'),
            ('somehow', r'不知为何[，,]|不知怎么[，,]', 'P2', '悬停式叙述：是否可删？'),
            ('it-is-worth', r'空气里(弥漫|飘荡)着', 'P2', '套话开头：考虑换个切入'),
        ],
    },
    'zh-fiction': {
        'name': '小说文本表达',
        'desc': '网文/小说描写里常见的模板化意象、外貌描写与情绪写法。',
        'rules': [
            ('wind-hair', r'(微风|清风)(拂过|吹过)(她|他)?的发梢', 'P1', '套路风景+人物描写'),
            ('sunlight-face', r'(阳光|月光)洒在(他|她|脸)', 'P1', '套路光效'),
            ('night-ink', r'夜色如墨|夜色阑珊|月黑风高', 'P2', '陈旧意象：看是否必需'),
            ('moon-water', r'月光如水|月光似水|皎洁的月光', 'P2', '陈旧意象'),
            ('blade-face', r'(刀削般|刀削似的|棱角分明)的(面庞|脸庞|脸)', 'P1', '网文外貌模板'),
            ('sharp-eyebrows', r'剑眉星目|浓眉大眼|面如冠玉', 'P1', '网文外貌模板'),
            ('thin-lips', r'薄唇轻启|薄唇微启', 'P1', '网文动作模板'),
            ('slender-fingers', r'修长的手指', 'P1', '外貌模板'),
            ('evil-smile', r'邪魅一笑|邪魅狂狷', 'P1', '网文套路'),
            ('eyes-darken', r'(眼神|眸子|眸色|眸光)(一暗|一沉|一冷)', 'P1', '模板化眼神变化'),
            ('between-brows', r'眉宇间(透着|带着)', 'P2', '套路神态'),
            ('indescribable', r'难以言喻的|说不上来的感觉|说不出的感觉', 'P1', '空泛形容：具体化'),
            ('unpredictable', r'让人捉摸不透|令人捉摸不透', 'P1', '万能人设词'),
            ('aura', r'气场(强大|十足|全开)|不怒自威', 'P1', '人设贴标签：用行为展示'),
            ('every-move', r'举手投足间|举手投足之间', 'P2', '译文腔'),
            ('talking-laughing', r'谈笑间|谈笑风生间', 'P2', '套话'),
            ('shiver', r'打个?了?寒颤|脊背(一凉|发凉)', 'P1', '情绪套路动作'),
        ],
    },
    'zh-narrative': {
        'name': '叙事表达',
        'desc': '解释性旁白、口头禅式转折与上帝视角，容易把小说写成说明书。',
        'rules': [
            ('this-means', r'这意味着', 'P1', '解释性旁白：删，让情节自己说话'),
            ('this-shows', r'这说明', 'P1', '解释性旁白'),
            ('he-realized', r'(他|她)(意识到|明白|这才明白|明白过来)', 'P1', '告知而非呈现：写成动作或念头'),
            ('thats-why', r'这就是为什么', 'P1', '翻译腔解释句'),
            ('in-other-words', r'换句话说', 'P1', '论文腔'),
            ('in-summary', r'总而言之|综上所述|总的说来', 'P1', '论文腔'),
            ('worth-mentioning', r'值得一提的是', 'P1', '论文腔'),
            ('at-same-time', r'与此同时[，,]?', 'P2', '转场套话：检查是否用得上'),
            ('meanwhile-elsewhere', r'与此同时[，,]?(在|另一边的)', 'P1', '转场套话'),
            ('elsewhere', r'(在城市的另一端|另一边[，,])', 'P2', '上帝视角转场'),
            ('unfold', r'(故事|一切|剧情)(才)?(刚刚)?(开始|拉开序幕)', 'P1', '总结式预告：删'),
            ('as-if-noticed', r'(仿佛|似乎)(察觉到了|意识到了)(他的|她的)目光', 'P1', '套路感知句'),
            ('fate', r'命运的(安排|捉弄|指引)', 'P2', '宿命论套话'),
            ('because-of-this', r'正因为如此[，,]', 'P2', '连接词腔'),
        ],
    },
    'zh-punctuation': {
        'name': '标点使用',
        'desc': '中文标点混用与情绪符号滥用。',
        'rules': [
            ('half-comma', r'[\u4e00-\u9fff],', 'P1', '中文后用了半角逗号'),
            ('half-period', r'[\u4e00-\u9fff]\.(?!\.)', 'P1', '中文后用了半角句号'),
            ('ellipsis', r'\.\.\.|。。。|……\.|\.……', 'P2', '省略号写法不统一：中文用「……」'),
            ('bang-run', r'[！!]{2,}', 'P1', '连续感叹号：情绪靠内容，不靠符号'),
            ('question-bang', r'[？?][！!]+|[！!]+[？?]', 'P2', '？！混用：控制频次'),
            ('em-dash', r'——{2,}|—{3,}', 'P2', '破折号重复'),
            ('double-period', r'。[。.]+', 'P2', '句号连用'),
        ],
    },
}

SEVERITY_ORDER = {'P0': 0, 'P1': 1, 'P2': 2}


def load_rule_overrides(root: Path | None) -> dict:
    """Optional .novel/skills/ai-flavor-rules.json overrides: {"enabled_packs": [...]}"""
    if root is None:
        return {}
    path = root / '.novel' / 'skills' / 'ai-flavor-rules.json'
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return {}


def split_sentences(text: str):
    """Yield (line_no, sentence_no, sentence) for plain text lines."""
    sentences = []
    for line_no, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()
        if not line:
            continue
        start = 0
        for m in SENTENCE_END.finditer(line):
            end = m.end()
            piece = line[start:end].strip()
            if piece:
                sentences.append((line_no, len(sentences) + 1, piece))
            start = end
        rest = line[start:].strip()
        if rest:
            sentences.append((line_no, len(sentences) + 1, rest))
    return sentences


def scan(path: Path, packs: list[str], overrides: dict | None = None):
    raw = path.read_text(encoding='utf-8', errors='replace')
    fm = FRONTMATTER.match(raw)
    body = raw[fm.end():] if fm else raw
    body = COMMENT.sub('', body)
    sentences = split_sentences(body)
    hits = []
    for line_no, sent_no, sentence in sentences:
        for pack in packs:
            for rule_id, pattern, severity, suggestion in PACKS[pack]['rules']:
                try:
                    m = re.search(pattern, sentence)
                except re.error:
                    continue
                if m:
                    hits.append({
                        'line': line_no,
                        'sentence': sent_no,
                        'text': sentence,
                        'pack': pack,
                        'rule': rule_id,
                        'severity': severity,
                        'match': m.group(0),
                        'suggestion': suggestion,
                    })
    hit_sentence_ids = {h['sentence'] for h in hits}
    return {
        'file': str(path),
        'packs': packs,
        'sentences': len(sentences),
        'hit_sentences': len(hit_sentence_ids),
        'hits': hits,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description='句级去 AI 味：定位可疑句子（只读，不修改正文）')
    parser.add_argument('chapter', nargs='?', help='章节文件路径')
    parser.add_argument('--packs', default='', help='启用的规则包，逗号分隔；all 表示全部启用')
    parser.add_argument('--root', default='.', help='项目根目录（用于读取 .novel/skills/ai-flavor-rules.json）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--list', action='store_true', help='列出规则包')
    args = parser.parse_args()

    if args.list:
        for pid, pack in PACKS.items():
            print(f"{pid} — {pack['name']}（{len(pack['rules'])} 条）")
            print(f"   {pack['desc']}")
        print('\n规则包默认关闭。启用：--packs <包名,...> 或 all；或在 .novel/skills/ai-flavor-rules.json 里写 {"enabled_packs": [...]}')
        return 0

    if not args.chapter:
        parser.error('需要指定章节文件，或使用 --list')

    path = Path(args.chapter)
    if not path.is_file():
        print(f'找不到章节文件：{path}', file=sys.stderr)
        return 2

    root = Path(args.root).expanduser().resolve() if args.root else None
    overrides = load_rule_overrides(root)

    enabled_raw = args.packs.strip()
    if enabled_raw:
        packs = list(PACKS) if enabled_raw == 'all' else [p.strip() for p in enabled_raw.split(',') if p.strip()]
        unknown = [p for p in packs if p not in PACKS]
        if unknown:
            print(f"未知规则包：{', '.join(unknown)}；可选：{', '.join(PACKS)} 或 all", file=sys.stderr)
            return 2
    else:
        configured = overrides.get('enabled_packs', []) if isinstance(overrides, dict) else []
        if not isinstance(configured, list):
            configured = []
        packs = [p for p in configured if p in PACKS]
        if not packs:
            print('未启用任何规则包（默认关闭）。', file=sys.stderr)
            print('用法：--packs zh-slop-core,zh-fiction 或 --packs all；', file=sys.stderr)
            print('或在 .novel/skills/ai-flavor-rules.json 写入 {"enabled_packs": ["zh-slop-core"]}', file=sys.stderr)
            return 3

    result = scan(path, packs, overrides)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    hits = result['hits']
    print(f"文件：{path}")
    print(f"规则包：{', '.join(packs)}")
    print(f"句子 {result['sentences']} 句 ｜ 命中 {result['hit_sentences']} 句（{len(hits)} 条规则命中）")
    if not hits:
        print('未命中。规则只是线索，不代表文本没有问题；也不代表命中了就一定要改。')
        return 0
    by_sev: dict[str, int] = {}
    for h in hits:
        by_sev[h['severity']] = by_sev.get(h['severity'], 0) + 1
    print('严重度：' + ' / '.join(f'{k} {v}' for k, v in sorted(by_sev.items(), key=lambda kv: SEVERITY_ORDER.get(kv[0], 9))))
    print()
    current = None
    for h in sorted(hits, key=lambda x: (x['sentence'], SEVERITY_ORDER.get(x['severity'], 9))):
        if h['sentence'] != current:
            current = h['sentence']
            print(f"[句 {h['sentence']} · 行 {h['line']}] {h['text']}")
        print(f"    - [{h['severity']}] {h['pack']}/{h['rule']}「{h['match']}」 → {h['suggestion']}")
    print('\n下一步（定点改写）：只改作者确认要改的句子；不要整章重写，不要改没命中的句子。')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
