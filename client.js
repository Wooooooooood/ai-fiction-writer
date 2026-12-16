/**
 * ai-fiction-writer — Web client half.
 *
 * Adds a small settings card to the plugin's page in the Plugins panel. The
 * master switch lives in this bundle's Host Config (volatile fields) and is
 * persisted through DSH's config forms; no separate HTTP API is needed.
 *
 * The character-ensemble feature is experimental and off by default. The card
 * is the only place a human turns it on; the Host reads the same Config to
 * decide whether to append the role-ensemble guidance to the system prompt.
 */
window.__ModuleLoader__.load({
  id: 'ai-fiction-writer',
  factory(require) {
    const React = require('react')
    const h = React.createElement
    const ENTRY_ID = 'ai-fiction-writer'
    const LOCALE_NS = 'aiFictionWriterSettings'

    const DICT = {
      zh: {
        title: '角色合演（实验）',
        desc: '写正文前，让在场关键角色各自由子智能体先演一遍，再由导演统稿。关闭时，不进入角色合演流程，不会创建角色子智能体。',
        masterLabel: '启用角色合演',
        masterHint: '总开关。开启后，新书和未单独设置的书默认使用；可在书里关闭。',
        askLabel: '每章开始前先询问',
        askHint: '开启后，每章第一次使用角色合演前先问你一次。',
        maxActorsLabel: '每场最多角色数',
        maxActorsHint: '可自行填写；每多一个角色就多一个子智能体调用。',
        keyScenesLabel: '只在关键场景使用',
        keyScenesHint: '群像、冲突、对话；关闭后各章场景都可使用。',
        footHint: '在 `.novel/config.yaml` 里设 `character_ensemble: false`，可单独关闭这本书。',
        summaryOn: '角色合演：已开启（写前由关键角色子智能体先演，再由导演统稿）',
        summaryOff: '角色合演：关闭（标准写作流程）',
        summaryUnavailable: '角色合演：配置暂不可用',
        loading: '正在读取配置…',
        unavailable: '当前环境不支持插件设置页；请在插件配置中设置 characterEnsemble。',
        readOnly: '当前配置为只读。',
        saved: '已保存',
        saveFailed: '保存失败，请重试',
        invalidActors: '请输入大于等于 1 的整数',
      },
      en: {
        title: 'Character ensemble (experimental)',
        desc: 'Before drafting, key on-scene characters each act through a subagent; the director then writes the final draft. When off, the character-ensemble flow is skipped and no character subagents are created.',
        masterLabel: 'Enable character ensemble',
        masterHint: 'Master switch. When on, new and unconfigured books use it by default; a book can opt out.',
        askLabel: 'Ask before each chapter',
        askHint: 'When on, ask once before the first ensemble use in a chapter.',
        maxActorsLabel: 'Max character actors per scene',
        maxActorsHint: 'Fill in any whole number; each character adds one subagent call.',
        keyScenesLabel: 'Only key scenes',
        keyScenesHint: 'Ensemble, conflict, and dialogue scenes; turn off to allow every chapter.',
        footHint: 'Set `character_ensemble: false` in `.novel/config.yaml` to disable it for one book.',
        summaryOn: 'Character ensemble: on (key characters act before the director drafts)',
        summaryOff: 'Character ensemble: off (standard writing flow)',
        summaryUnavailable: 'Character ensemble: settings unavailable',
        loading: 'Loading settings…',
        unavailable: 'Plugin settings are not available here; set characterEnsemble in the plugin configuration.',
        readOnly: 'Settings are read-only.',
        saved: 'Saved',
        saveFailed: 'Save failed; please try again',
        invalidActors: 'Enter a whole number of 1 or more',
      },
    }

    const CSS = `
.afw-card{box-sizing:border-box;max-width:640px;border:1px solid var(--dsw-alias-border-l1);border-radius:12px;background:var(--dsw-alias-bg-layer-1);color:var(--dsw-alias-label-primary);padding:16px;display:flex;flex-direction:column;gap:14px;font-size:13px;line-height:1.5}
.afw-head{display:flex;flex-direction:column;gap:4px}
.afw-title{font-size:14px;font-weight:600}
.afw-desc,.afw-hint,.afw-foot{margin:0;color:var(--dsw-alias-label-secondary);font-size:12px}
.afw-row{display:flex;align-items:center;justify-content:space-between;gap:16px}
.afw-row+.afw-row{margin-top:10px}
.afw-rowText{display:flex;flex-direction:column;gap:2px;min-width:0}
.afw-label{font-size:13px}
.afw-advanced{display:flex;flex-direction:column;padding:12px;border:1px solid var(--dsw-alias-border-l1);border-radius:8px;background:var(--dsw-alias-bg-base)}
.afw-advanced[data-disabled="true"]{opacity:.55}
.afw-switch{flex:none;width:34px;height:20px;border-radius:999px;border:1px solid var(--dsw-alias-border-l2);background:var(--dsw-alias-border-l2);padding:2px;display:inline-flex;align-items:center;cursor:pointer;box-sizing:border-box;transition:background .15s ease}
.afw-switch[data-on="true"]{background:var(--dsw-alias-brand-primary);border-color:var(--dsw-alias-brand-primary)}
.afw-switch:disabled{opacity:.5;cursor:not-allowed}
.afw-switch:focus-visible{outline:2px solid var(--dsw-alias-brand-primary);outline-offset:2px}
.afw-knob{width:14px;height:14px;border-radius:50%;background:var(--dsw-alias-bg-base);display:block;transform:translateX(0);transition:transform .15s ease}
.afw-switch[data-on="true"] .afw-knob{transform:translateX(14px)}
.afw-input{font:inherit;font-size:12px;color:var(--dsw-alias-label-primary);background:var(--dsw-alias-bg-base);border:1px solid var(--dsw-alias-border-l1);border-radius:6px;padding:3px 6px;width:64px;box-sizing:border-box}
.afw-input:disabled{opacity:.5;cursor:not-allowed}
.afw-input:focus-visible{outline:2px solid var(--dsw-alias-brand-primary);outline-offset:2px}
.afw-notice{font-size:12px;margin:0}
.afw-notice[data-tone="error"]{color:var(--dsw-alias-state-error-primary)}
.afw-notice[data-tone="success"]{color:var(--dsw-alias-state-success-primary)}
.afw-summary{font-size:13px;color:var(--dsw-alias-label-secondary)}
`

    function Switch(props) {
      return h('button', {
        type: 'button',
        role: 'switch',
        'aria-checked': props.checked === true ? 'true' : 'false',
        'aria-label': props.label,
        disabled: props.disabled === true,
        onClick: props.onClick,
        className: 'afw-switch',
        'data-on': props.checked === true ? 'true' : 'false',
        'data-afw': props.testId,
      }, h('span', { className: 'afw-knob' }))
    }

    function makeSettingsCard(scope, locale) {
      const subscribe = (listener) => (
        scope !== undefined && scope !== null && typeof scope.subscribe === 'function'
          ? scope.subscribe(listener)
          : () => {}
      )
      const readSnapshot = () => (
        scope !== undefined && scope !== null && typeof scope.getSnapshot === 'function'
          ? scope.getSnapshot()
          : null
      )

      function useTranslate() {
        const force = React.useReducer((count) => count + 1, 0)[1]
        React.useEffect(() => {
          const unsubscribe = locale.subscribe(force)
          return typeof unsubscribe === 'function' ? unsubscribe : undefined
        }, [])
        return locale.bind(LOCALE_NS)
      }

      function SettingsCard(props) {
        const t = useTranslate()
        const state = React.useSyncExternalStore(subscribe, readSnapshot, readSnapshot)
        const [busy, setBusy] = React.useState(false)
        const [notice, setNotice] = React.useState(null)
        const [actorDraft, setActorDraft] = React.useState('')
        const view = props !== undefined && props !== null && props.view === 'summary' ? 'summary' : 'page'
        const ready = state !== undefined && state !== null && state.status === 'ready'
        const value = ready && state.value !== undefined && state.value !== null ? state.value : {}
        const master = value.characterEnsemble === true
        const rawMaxActors = Number(value.characterEnsembleMaxActors)
        const maxActors = Number.isFinite(rawMaxActors) && rawMaxActors >= 1 ? Math.round(rawMaxActors) : 4

        React.useEffect(() => {
          if (ready) setActorDraft(String(maxActors))
        }, [ready, maxActors])

        if (view === 'summary') {
          if (!ready) {
            return h('span', { className: 'afw-summary', 'data-afw': 'summary' }, t('summaryUnavailable'))
          }
          return h('span', { className: 'afw-summary', 'data-afw': 'summary' }, t(master ? 'summaryOn' : 'summaryOff'))
        }

        const style = h('style', null, CSS)

        if (!ready) {
          const message = state !== undefined && state !== null && state.status === 'loading'
            ? t('loading')
            : t('unavailable')
          return h('div', { className: 'afw-card', 'data-afw': 'unavailable' }, style, h('p', { className: 'afw-hint' }, message))
        }

        const writable = state.writable === true
        const keyScenesOnly = value.characterEnsembleKeyScenesOnly !== false
        const askBeforeUse = value.characterEnsembleAskBeforeUse === true

        function commit(field, next) {
          if (!writable || busy || scope === undefined || scope === null || typeof scope.set !== 'function') return
          setBusy(true)
          setNotice(null)
          Promise.resolve()
            .then(() => scope.set(field, next))
            .then((accepted) => {
              setBusy(false)
              setNotice(accepted === true ? 'saved' : 'saveFailed')
            }, () => {
              setBusy(false)
              setNotice('saveFailed')
            })
        }

        function commitActors() {
          const text = String(actorDraft === null || actorDraft === undefined ? '' : actorDraft).trim()
          if (!/^\d+$/.test(text) || Number(text) < 1) {
            setActorDraft(String(maxActors))
            setNotice('invalidActors')
            return
          }
          const next = Number(text)
          setActorDraft(String(next))
          if (next !== maxActors) commit('characterEnsembleMaxActors', next)
        }

        const advancedDisabled = !master || !writable || busy

        return h('div', { className: 'afw-card', 'data-afw': 'settings' },
          style,
          h('div', { className: 'afw-head' },
            h('div', { className: 'afw-title' }, t('title')),
            h('p', { className: 'afw-desc' }, t('desc')),
          ),
          h('div', { className: 'afw-row' },
            h('div', { className: 'afw-rowText' },
              h('div', { className: 'afw-label' }, t('masterLabel')),
              h('p', { className: 'afw-hint' }, t('masterHint')),
            ),
            h(Switch, {
              checked: master,
              disabled: !writable || busy,
              label: t('masterLabel'),
              testId: 'character-ensemble-master',
              onClick: () => commit('characterEnsemble', !master),
            }),
          ),
          h('div', { className: 'afw-advanced', 'data-disabled': master ? 'false' : 'true' },
            h('div', { className: 'afw-row' },
              h('div', { className: 'afw-rowText' },
                h('div', { className: 'afw-label' }, t('askLabel')),
                h('p', { className: 'afw-hint' }, t('askHint')),
              ),
              h(Switch, {
                checked: askBeforeUse,
                disabled: advancedDisabled,
                label: t('askLabel'),
                testId: 'character-ensemble-ask',
                onClick: () => commit('characterEnsembleAskBeforeUse', !askBeforeUse),
              }),
            ),
            h('div', { className: 'afw-row' },
              h('div', { className: 'afw-rowText' },
                h('div', { className: 'afw-label' }, t('maxActorsLabel')),
                h('p', { className: 'afw-hint' }, t('maxActorsHint')),
              ),
              h('input', {
                type: 'number',
                min: 1,
                step: 1,
                inputMode: 'numeric',
                className: 'afw-input',
                'aria-label': t('maxActorsLabel'),
                disabled: advancedDisabled,
                value: actorDraft,
                'data-afw': 'character-ensemble-max-actors',
                onChange: (event) => {
                  setActorDraft(event.target.value)
                  if (notice === 'invalidActors') setNotice(null)
                },
                onBlur: commitActors,
                onKeyDown: (event) => {
                  if (event.key === 'Enter') {
                    event.preventDefault()
                    commitActors()
                  }
                },
              }),
            ),
            h('div', { className: 'afw-row' },
              h('div', { className: 'afw-rowText' },
                h('div', { className: 'afw-label' }, t('keyScenesLabel')),
                h('p', { className: 'afw-hint' }, t('keyScenesHint')),
              ),
              h(Switch, {
                checked: keyScenesOnly,
                disabled: advancedDisabled,
                label: t('keyScenesLabel'),
                testId: 'character-ensemble-key-scenes',
                onClick: () => commit('characterEnsembleKeyScenesOnly', !keyScenesOnly),
              }),
            ),
          ),
          h('p', { className: 'afw-foot' }, t('footHint')),
          writable ? null : h('p', { className: 'afw-hint' }, t('readOnly')),
          notice === null ? null : h('p', {
            className: 'afw-notice',
            role: 'status',
            'data-tone': notice === 'saved' ? 'success' : 'error',
          }, t(notice)),
        )
      }

      return SettingsCard
    }

    return {
      inject: ['slots', 'locale'],
      apply(ctx) {
        ctx.effect(() => ctx.locale.register(LOCALE_NS, DICT), 'ai-fiction-writer: settings locale')
        ctx.inject(['configForms'], (forms) => {
          let scope
          try {
            scope = forms.configForms.get(ENTRY_ID)
          } catch {
            scope = undefined
          }
          if (scope === undefined || scope === null) return
          const SettingsCard = makeSettingsCard(scope, ctx.locale)
          ctx.slots.inject('plugins.bundle.config', () => ctx.slots.register({
            name: 'plugins.bundle.config',
            key: ENTRY_ID,
            locale: LOCALE_NS,
          }, SettingsCard))
        })
      },
    }
  },
})
