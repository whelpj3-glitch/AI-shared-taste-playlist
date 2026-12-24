import { defineStore } from 'pinia'
import { http } from '../api/http'

const TOKEN_KEY = 'mood-auth-token'
function readToken() {
  try { return sessionStorage.getItem(TOKEN_KEY) || '' } catch { return '' }
}

let restoration

export const useAccountsStore = defineStore('accounts', {
  state: () => ({ key: readToken(), me: null }),
  actions: {
    setToken(key) {
      this.me = null
      this.key = key
      try {
        if (key) sessionStorage.setItem(TOKEN_KEY, key)
        else sessionStorage.removeItem(TOKEN_KEY)
      } catch { /* Keep the session in memory when browser storage is blocked. */ }
    },
    restore() {
      restoration ??= this.key ? this.loadMe().catch(() => {}) : Promise.resolve()
      return restoration
    },
    async login(body) {
      this.setToken((await http.post('/accounts/login/', body)).data.key)
      await this.loadMe()
    },
    async signup(body) {
      this.setToken((await http.post('/accounts/signup/', body)).data.key)
      await this.loadMe()
    },
    async googleClientId() { return (await http.get('/accounts/google/')).data.client_id },
    async google(credential) {
      const { data } = await http.post('/accounts/google/', { credential })
      this.setToken(data.key)
      await this.loadMe()
      return data.created
    },
    async loadMe() {
      const key = this.key
      const { data } = await http.get('/accounts/me/')
      if (key === this.key) this.me = data
    },
    async saveGenres(favorite_genres) {
      const key = this.key
      const { data } = await http.patch('/accounts/me/', { favorite_genres })
      if (key === this.key && this.me) this.me.favorite_genres = data.favorite_genres
    },
    async saveDesign(settings) {
      return (await http.patch('/accounts/me/', settings)).data
    },
    async savePlaylistView(playlist_view) {
      const key = this.key
      const { data } = await http.patch('/accounts/me/', { playlist_view })
      if (key === this.key && this.me) this.me.playlist_view = data.playlist_view
    },
    async logout() {
      const key = this.key
      try {
        await http.post('/accounts/logout/')
      } catch (error) {
        if (error.response?.status !== 401) throw error
      }
      if (key === this.key) this.clear()
    },
    clear() { this.setToken('') },
  },
})
