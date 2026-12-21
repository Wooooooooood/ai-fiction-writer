# AI 味规则包（句子级定位）

> 配合 `scripts/scan_ai_flavor.py` 使用。四组规则包默认全部关闭，由作者按需启用。
> 规则是线索不是判决：命中不代表必须改，没命中也不代表没问题。

## 启用方式

```bash
# 一次只启用某几组
python3 .novel/scripts/scan_ai_flavor.py chapters/vol1-开篇/ch05-示例.md --packs zh-slop-core,zh-fiction

# 全开
python3 .novel/scripts/scan_ai_flavor.py chapters/vol1-开篇/ch05-示例.md --packs all

# 结构化输出
python3 .novel/scripts/scan_ai_flavor.py chapters/vol1-开篇/ch05-示例.md --packs all --json

# 列出所有规则包
python3 .novel/scripts/scan_ai_flavor.py --list
```

想在项目里固定启用哪些包，写 `.novel/skills/ai-flavor-rules.json`：

```json
{
  "enabled_packs": ["zh-slop-core"]
}
```

不传 `--packs` 且没有这个文件时，脚本不会扫描，只提示如何启用。

## 四组规则包

### zh-slop-core — 中文 AI 常见表达（25 条）

| 规则 id | 命中示例 | 建议 |
|---------|---------|------|
| emotion-label | 感到一阵愤怒 | 情绪直给：用动作/生理反应替代 |
| emotion-label2 | 产生了一丝好感 | 用行为细节表现态度变化 |
| inner-ripple | 心中涌起一股 | 删，或改成动作 |
| eyes-flash | 眼中闪过一丝异色 | 模板化眼神：换具体动作 |
| smirk | 嘴角微微上扬 | 写出这个表情独有的细节 |
| heart-jolt | 心中一惊 | 用外部动作带出 |
| meaningful | 意味深长地看 | 写清楚到底什么意思 |
| calmly | 不动声色地 | 换成可见动作 |
| deep-breath | 深吸一口气 | 高频套路，连用即模板 |
| slowly | 缓缓开口 | 「缓缓」滥用 |
| air-frozen | 空气仿佛凝固 | 用在场者的具体反应替代 |
| time-frozen | 时间仿佛静止 | 删或换细节 |
| involuntary | 不由自主地 / 下意识地 | 万能副词 |
| unbelievable | 难以置信 | 直接贴标签 |
| mixed-feelings | 五味杂陈 | 展开成具体感受 |
| warm-current | 一股暖流涌上心头 | 套路抒情 |
| bitter-smile | 嘴角泛起一丝苦笑 | 模板化笑容 |
| handsome-deep | 眼神深邃如海 | 比喻套话 |
| all-of-it | 这一切的一切 | 翻译腔赘词 |
| gears-of-fate | 命运的齿轮开始转动 | 解说式套话 |
| seems-to-say | 仿佛在诉说着 | 拟人套话 |
| complex-gaze | 流露出复杂的眼神 | 空话，写具体 |
| suddenly | 就在这时， | 叙事填充词 |
| somehow | 不知为何， | 悬停式叙述 |
| it-is-worth | 空气里弥漫着 | 套话开头 |

### zh-fiction — 小说文本表达（17 条）

wind-hair（微风拂过发梢）、sunlight-face（阳光洒在脸上）、night-ink（夜色如墨）、moon-water（月光如水）、blade-face（刀削般的面庞）、sharp-eyebrows（剑眉星目）、thin-lips（薄唇轻启）、slender-fingers（修长的手指）、evil-smile（邪魅一笑）、eyes-darken（眸色一暗）、between-brows（眉宇间透着）、indescribable（难以言喻的）、unpredictable（让人捉摸不透）、aura（气场强大 / 不怒自威）、every-move（举手投足间）、talking-laughing（谈笑间）、shiver（打了个寒颤 / 脊背一凉）。

### zh-narrative — 叙事表达（14 条）

this-means（这意味着）、this-shows（这说明）、he-realized（他意识到 / 他明白）、thats-why（这就是为什么）、in-other-words（换句话说）、in-summary（总而言之）、worth-mentioning（值得一提的是）、at-same-time（与此同时）、meanwhile-elsewhere（与此同时，在…）、elsewhere（城市的另一端）、unfold（故事才刚刚开始）、as-if-noticed（仿佛察觉到了目光）、fate（命运的捉弄）、because-of-this（正因为如此）。

### zh-punctuation — 标点使用（7 条）

half-comma（中文后半角逗号）、half-period（中文后半角句号）、ellipsis（... 或 。。。）、bang-run（连续感叹号）、question-bang（？！混用）、em-dash（破折号重复）、double-period（句号连用）。

## 使用边界

- **只定位，不自动改写**：给作者看「哪句、命中什么、建议怎么改」，由作者逐句挑选。
- **只改命中的句子**：作者确认后逐句写回，不改没命中的句子，不整章重写。
- **不改人物口吻**：改写保留原意、人设与方言习惯；角色的口头禅被命中时先问作者。
- **不要把命中率当评分**：它是排查线索。
- 改完只走修改模式：小改动（<500 字）可按规则只记修改记录。
