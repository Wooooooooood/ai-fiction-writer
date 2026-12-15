/**
 * ai-fiction-writer — DeepSeek Harness Host plugin.
 *
 * Registers the novel-writing skills shipped under 纯净版skill/ into the host
 * skill catalog. Skill bodies stay in their own SKILL.md files; this plugin
 * reads them at activation and registers each one with the skills service.
 * It adds no tools, network requests, or configuration.
 */

import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = dirname(fileURLToPath(import.meta.url))
const SKILLS_DIR = join(ROOT, '纯净版skill')
const SCRIPTS_DIR = join(SKILLS_DIR, 'scripts')
const SKILL_NAME = /^[a-z0-9][a-z0-9-]*$/

export const inject = ['skills']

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
}
