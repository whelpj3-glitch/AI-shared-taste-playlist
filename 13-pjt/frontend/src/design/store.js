import { defineStore } from 'pinia'
import { useAccountsStore } from '../stores/accounts'
import { layoutFor, STYLES, THEMES } from './options'

const KEY = 'mood-design'
const DEFAULTS = { theme: THEMES[0].id, style: STYLES[0].id }
const known = (options, id) => options.find(item => item.id === id) ?? options[0]
let pending = Promise.resolve()

function normalize({ theme, style }) {
  return { theme: known(THEMES, theme).id, style: known(STYLES, style).id }
}

function writeGuest(choice) {
  try { localStorage.setItem(KEY, JSON.stringify(choice)); return true } catch { return false }
}

function readGuest() {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY))
    if (!saved || typeof saved !== 'object') return { ...DEFAULTS }
    if ('theme' in saved || 'style' in saved) return normalize(saved)
    const style = STYLES.find(item => item.layouts.home === saved.home?.layout)?.id
    const migrated = normalize({ theme: saved.home?.theme, style })
    writeGuest(migrated)
    return migrated
  } catch { return { ...DEFAULTS } }
}

export const useDesignStore = defineStore('design', {
  state: () => ({ guest: readGuest(), account: null, version: 0, saveError: '' }),
  getters: {
    choice: state => state.account ?? state.guest,
    theme() { return known(THEMES, this.choice.theme) },
    layout() { return page => layoutFor(known(STYLES, this.choice.style), page) },
  },
  actions: {
    useAccount(key, profile) {
      this.version++
      this.saveError = ''
      this.account = key ? normalize({ theme: profile?.design_theme, style: profile?.design_style }) : null
    },
    set(changes) {
      const accounts = useAccountsStore()
      const choice = normalize({ ...this.choice, ...changes })
      const { key } = accounts
      const version = ++this.version
      this.saveError = ''
      if (!key) {
        this.guest = choice
        if (!writeGuest(choice)) this.saveError = '이 브라우저에 디자인을 저장하지 못했어요.'
        return
      }

      this.account = choice
      // Serialize requests so a slower earlier edit cannot overwrite the latest design.
      pending = pending.then(async () => {
        if (accounts.key !== key) return
        try {
          await accounts.saveDesign({ design_theme: choice.theme, design_style: choice.style })
        } catch {
          if (accounts.key === key && this.version === version) {
            this.saveError = '디자인을 계정에 저장하지 못했어요. 선택한 디자인은 이 화면에 적용돼 있어요.'
          }
        }
      })
    },
    reset() { this.set(DEFAULTS) },
  },
})
