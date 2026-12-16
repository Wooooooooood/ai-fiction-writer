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
import { createRequire } from 'node:module'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = dirname(fileURLToPath(import.meta.url))
const SKILLS_DIR = join(ROOT, '纯净版skill')
const SCRIPTS_DIR = join(SKILLS_DIR, 'scripts')
const INIT_SCRIPT = join(SCRIPTS_DIR, 'init_workspace.py')
const SKILL_NAME = /^[a-z0-9][a-z0-9-]*$/

export const inject = ['skills']

/**
 * DSH ships @deepseek-ai/schemastery as a shared package. A profile-installed
 * bundle resolves it directly; a locally linked bundle (the development setup
 * of this repository) resolves it through the active profile when the bare
 * import cannot be found from the symlink target.
 */
function loadSchemastery() {
  try {
    const loaded = createRequire(import.meta.url)('@deepseek-ai/schemastery')
    return loaded.default ?? loaded
  } catch (primaryError) {
    const profileDir = process.env.DSH_PROFILE_DIR
      || (process.env.DSH_HOME && process.env.DSH_PROFILE
        ? join(process.env.DSH_HOME, 'profiles', process.env.DSH_PROFILE)
        : '')
    if (!profileDir) throw primaryError
    try {
      const loaded = createRequire(join(profileDir, 'package.json'))('@deepseek-ai/schemastery')
      return loaded.default ?? loaded
    } catch {
      throw primaryError
    }
  }
}

const Schema = loadSchemastery()

/**
 * 角色合演（实验）配置。字段都是 volatile：设置卡修改后立即生效，
 * 无需重新加载插件。默认总开关关闭，关闭时写作流程与旧版本完全一致。
 */
export const Config = Schema.object({
  characterEnsemble: Schema.boolean().default(false).volatile(),
  characterEnsembleAskBeforeUse: Schema.boolean().default(false).volatile(),
  characterEnsembleMaxActors: Schema.number().min(2).max(4).default(4).volatile(),
  characterEnsembleKeyScenesOnly: Schema.boolean().default(true).volatile(),
})

const WORKFLOW_GUIDANCE = [
  'AI 小说创作助手（ai-fiction-writer）已启用 10 个 novel-* 技能。遇到小说创作请求先用 skill 工具加载对应技能：大纲 novel-outline、角色 novel-character、知识库 novel-knowledge、世界观 novel-worldbuilding、正文 novel-writing、逻辑 novel-logic、进度 novel-progress、去 AI 味 novel-humanizer、审稿 novel-review、扫榜拆文 novel-analyze。',
  '写正文或续写前必须加载 novel-writing，并遵循其确认流程（读上下文 → 场景微逻辑卡 → 细纲，等作者确认后再写正文）；同时加载 novel-logic 与 novel-progress，写完后按需加载 novel-humanizer 和 novel-review。',
  '工作区约定：正文在项目根目录 chapters/vol{N}-{卷名}/ch{NN}-{标题}.md；设定与追踪数据在 .novel/。项目阶段记录在 .novel/config.yaml 的 stage（选题/大纲/设定/开写/精修）；每完成一个阶段或一章，更新 stage，并在回复末尾给出一行「当前阶段：… ｜ 下一步：…」。',
  `如果当前工作区还没有 .novel/，先问作者 3–4 个简短问题（书名、题材/平台、总字数与单章目标字数；作者说直接开始就用默认值），然后用 shell 运行 python3 "${INIT_SCRIPT}" 创建骨架（只补缺失文件，不会覆盖已有内容），并把答案写进 .novel/config.yaml。`,
  '写前上下文优先运行 python3 .novel/scripts/build_context.py --chapter {N}，读生成的 .novel/progress/context/ch{NN}-context.md；进度/字数/伏笔体检用 python3 .novel/scripts/novel_status.py；脚本不在工作区时按技能加载提示从插件复制。DSH 没有 novel: 命令；状态变更直接修改对应 Markdown / JSON 文件。',
  '角色合演（实验）默认关闭：只有当系统提示明确说明角色合演总开关已开启时，才按 novel-writing 的可选步骤使用角色子智能体；否则不要调用角色子智能体。',
].join('\n')

/** Read a possibly-volatile Config field, falling back for tests / old hosts. */
function readConfigValue(config, key, fallback) {
  if (config === undefined || config === null) return fallback
  const field = config[key]
  if (field === undefined || field === null) return fallback
  const value = typeof field.get === 'function' ? field.get() : field
  return value === undefined || value === null ? fallback : value
}

/**
 * Appended to the always-on workflow guidance only while the plugin master
 * switch is on. The gate is repeated here so a session with the switch off
 * never sees instructions to spawn character subagents.
 */
function buildCharacterEnsembleGuidance(config) {
  const rawMaxActors = Number(readConfigValue(config, 'characterEnsembleMaxActors', 4))
  const maxActors = Number.isFinite(rawMaxActors) ? Math.max(2, Math.min(4, Math.round(rawMaxActors))) : 4
  const keyScenesOnly = readConfigValue(config, 'characterEnsembleKeyScenesOnly', true) !== false
  const askBeforeUse = readConfigValue(config, 'characterEnsembleAskBeforeUse', false) === true
  return [
    '【角色合演 · 总开关已开启（实验）】',
    '仅当当前项目 `.novel/config.yaml` 的 `character_ensemble` 不为 false，且作者没有说“不用角色合演”时，在细纲确认后、写正文前，执行 `novel-writing` 中「角色合演（可选）」步骤；若该字段为 false、没有 `.novel/` 或没有角色卡，则按标准十步流程。',
    `- 你当导演；演员是临时子智能体（不要用 subagent_fork，也不要用 Agent Teams）：每场最多 ${maxActors} 个在场关键角色，${keyScenesOnly ? '只在群像、冲突、对话等关键场景使用，其余场景跳过。' : '各章场景都可以使用，但单人推进/说明性段落仍可跳过。'}`,
    '- 每个演员只拿自己的角色卡、当前状态、已知信息与本场 brief；不写整章、不改文件、不看后文或作者真相；只输出意图、动作、台词、情绪与越界提醒。',
    '- 导演裁决冲突并写最终正文。角色只能提议，不能改大纲、设定、进度或时间线；偏离大纲的建议记录下来交作者拍板。',
    '- 裁判沿用 novel-logic（知情边界、时间线、能力边界）与 novel-humanizer/novel-review（口吻、OOC、去 AI 味）。',
    '- 若角色卡缺失，先用 novel-character 补卡或跳过角色合演；没有可用的子智能体能力时，用单智能体角色模拟并在回复中说明。',
    askBeforeUse ? '- 每章第一次执行角色合演前，先问作者一次“本章是否使用角色合演？”，得到同意才执行。' : '',
    '- 角色合演总开关、本书 `character_ensemble`、演员人数与场景范围只由作者在插件设置或本书配置中决定；不要自行修改。',
  ].filter(Boolean).join('\n')
}

function buildWorkflowGuidance(config) {
  if (readConfigValue(config, 'characterEnsemble', false) !== true) return WORKFLOW_GUIDANCE
  return WORKFLOW_GUIDANCE + '\n\n' + buildCharacterEnsembleGuidance(config)
}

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

export function apply(ctx, config) {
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
        text: () => buildWorkflowGuidance(config),
      })
    }, 'ai-fiction-writer: workflow guidance')
  })
}
