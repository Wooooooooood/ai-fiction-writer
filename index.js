/**
 * ai-fiction-writer — DeepSeek Harness Host plugin.
 *
 * Registers the novel-writing skills shipped under 纯净版skill/ into the host
 * skill catalog and adds a short always-on workflow guide. Skill bodies stay
 * in their own SKILL.md files; this plugin reads them at activation and
 * registers each one with the skills service. It adds no tools, network
 * requests, or configuration.
 */

import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = dirname(fileURLToPath(import.meta.url))
const SKILLS_DIR = join(ROOT, '纯净版skill')
const SCRIPTS_DIR = join(SKILLS_DIR, 'scripts')
const INIT_SCRIPT = join(SCRIPTS_DIR, 'init_workspace.py')
const SKILL_NAME = /^[a-z0-9][a-z0-9-]*$/

export const inject = ['skills']

const WORKFLOW_GUIDANCE = [
  'AI 小说创作助手（ai-fiction-writer）已启用 10 个 novel-* 技能。遇到小说创作请求先用 skill 工具加载对应技能：大纲 novel-outline、角色 novel-character、知识库 novel-knowledge、世界观 novel-worldbuilding、正文 novel-writing、逻辑 novel-logic、进度 novel-progress、去 AI 味 novel-humanizer、审稿 novel-review、扫榜拆文 novel-analyze。',
  '写正文或续写前必须加载 novel-writing，并遵循其确认流程（读上下文 → 场景微逻辑卡 → 细纲，等作者确认后再写正文）；同时加载 novel-logic 与 novel-progress，写完后按需加载 novel-humanizer 和 novel-review。',
  '工作区约定：正文在项目根目录 chapters/vol{N}-{卷名}/ch{NN}-{标题}.md；设定与追踪数据在 .novel/。项目阶段记录在 .novel/config.yaml 的 stage（选题/大纲/设定/开写/精修）；每完成一个阶段或一章，更新 stage，并在回复末尾给出一行「当前阶段：… ｜ 下一步：…」。',
  `如果当前工作区还没有 .novel/，先问作者 3–4 个简短问题（书名、题材/平台、总字数与单章目标字数；作者说直接开始就用默认值），然后用 shell 运行 python3 "${INIT_SCRIPT}" 创建骨架（只补缺失文件，不会覆盖已有内容），并把答案写进 .novel/config.yaml。`,
  '写前上下文优先运行 python3 .novel/scripts/build_context.py --chapter {N}，读生成的 .novel/progress/context/ch{NN}-context.md；进度/字数/伏笔体检用 python3 .novel/scripts/novel_status.py；脚本不在工作区时按技能加载提示从插件复制。DSH 没有 novel: 命令；状态变更直接修改对应 Markdown / JSON 文件。',
].join('\n')

/** Run `use(service)` once the named optional service becomes available. */
function optionalService(ctx, name, use) {
  if (ctx === undefined || ctx === null || typeof ctx.inject !== 'function') return
  const warn = (error) => {
    if (typeof ctx.logger?.warn !== 'function') return
    ctx.logger.warn('[ai-fiction-writer] ' + name + ' wiring skipped: ' + String((error && error.message) || error))
  }
  try {
    ctx.inject([name], function (injected) {
      try {
        let service
        try {
          service = injected[name]
        } catch {}
        if (service === undefined && typeof injected.get === 'function') {
          service = injected.get(name)
        }
        if (service !== undefined) use(service)
      } catch (error) {
        warn(error)
      }
    })
  } catch (error) {
    warn(error)
  }
}

function stripQuotes(value) {
  const text = value.trim()
  if (
    text.length >= 2
    && ((text.startsWith('"') && text.endsWith('"'))
      || (text.startsWith("'") && text.endsWith("'")))
  ) {
    return text.slice(1, -1)
  }
  return text
}

/** Read the simple YAML frontmatter used by this repository's SKILL.md files. */
function parseSkill(text, dirName) {
  const match = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?/.exec(text)
  if (match === null) {
    return { name: dirName, description: '', content: text }
  }
  const fields = {}
  const lines = match[1].split(/\r?\n/)
  for (let i = 0; i < lines.length; i += 1) {
    const line = /^([A-Za-z0-9_-]+):\s*(.*)$/.exec(lines[i])
    if (line === null) continue
    const key = line[1]
    let value = line[2].trim()
    if (value === '|' || value === '>' || value === '|-' || value === '>-') {
      const folded = value.startsWith('>')
      const parts = []
      while (i + 1 < lines.length && (/^\s+/.test(lines[i + 1]) || lines[i + 1].trim() === '')) {
        i += 1
        parts.push(lines[i].replace(/^\s+/, ''))
      }
      value = folded ? parts.join(' ').trim() : parts.join('\n').trim()
    } else {
      value = stripQuotes(value)
    }
    fields[key] = value
  }
  return {
    name: fields.name || dirName,
    description: fields.description || '',
    content: text.slice(match[0].length),
  }
}

/** `.novel/scripts/<name>.py` paths in a skill body that this bundle ships. */
function bundledScripts(body) {
  const names = new Set()
  for (const match of body.matchAll(/\.novel\/scripts\/([A-Za-z0-9._-]+\.py)/g)) {
    const name = match[1]
    if (existsSync(join(SCRIPTS_DIR, name))) names.add(name)
  }
  return [...names]
}

function scriptHint(body) {
  const scripts = bundledScripts(body)
  if (scripts.length === 0) return ''
  const rows = scripts
    .map((name) => `- \`${name}\`：\`${join(SCRIPTS_DIR, name)}\``)
    .join('\n')
  return [
    '> **DSH 插件提示（ai-fiction-writer）**：本 Skill 提到的 `.novel/scripts/*.py` 若当前工作区还没有，请先复制插件自带的脚本再运行（已存在则跳过）：',
    rows,
    '> 复制命令示例：`mkdir -p .novel/scripts && cp "<上面的脚本路径>" .novel/scripts/`。',
    '',
    '',
  ].join('\n')
}

function loadSkills() {
  const entries = []
  for (const entry of readdirSync(SKILLS_DIR, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue
    const dir = join(SKILLS_DIR, entry.name)
    const file = join(dir, 'SKILL.md')
    if (!existsSync(file) || !statSync(file).isFile()) continue
    const parsed = parseSkill(readFileSync(file, 'utf8'), entry.name)
    if (!SKILL_NAME.test(parsed.name)) {
      throw new Error(`invalid skill name "${parsed.name}" in ${file}`)
    }
    if (parsed.description === '') {
      throw new Error(`missing description in ${file}`)
    }
    entries.push({
      name: parsed.name,
      description: parsed.description,
      content: scriptHint(parsed.content) + parsed.content,
      resourceBase: { kind: 'directory', path: dir },
    })
  }
  return entries.sort((a, b) => a.name.localeCompare(b.name))
}

export function apply(ctx) {
  let entries
  try {
    entries = loadSkills()
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    if (typeof ctx.logger?.warn === 'function') {
      ctx.logger.warn('[ai-fiction-writer] skills were not registered: ' + message)
    }
    return
  }
  for (const entry of entries) {
    ctx.effect(
      () => ctx.skills.register({
        name: entry.name,
        description: entry.description,
        content: entry.content,
        source: 'runtime',
        resourceBase: entry.resourceBase,
        invocation: { modelInvocable: true, userInvocable: true },
      }),
      'ai-fiction-writer: skill ' + entry.name,
    )
  }

  optionalService(ctx, 'systemPrompt', function (systemPrompt) {
    if (typeof systemPrompt.section !== 'function') return
    ctx.effect(function () {
      return systemPrompt.section({
        name: 'ai-fiction-writer:workflow',
        order: 156,
        text: WORKFLOW_GUIDANCE,
      })
    }, 'ai-fiction-writer: workflow guidance')
  })
}
