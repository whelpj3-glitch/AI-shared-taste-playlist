// 양우진/F01,F02,F13. 토큰은 메모리에만 보관. 새로고침 시 재로그인.
import { defineStore } from 'pinia'
import { http } from '../api/http'
export const useAccountsStore = defineStore('accounts', {
  state: () => ({ key: '', me: null }),
  actions: {
    async login(body) { this.key = (await http.post('/accounts/login/', body)).data.key; await this.loadMe() },
    async signup(body) { this.key = (await http.post('/accounts/signup/', body)).data.key; await this.loadMe() },
    async loadMe() { this.me = (await http.get('/accounts/me/')).data },
    async saveGenres(favorite_genres) { this.me = (await http.patch('/accounts/me/', { favorite_genres })).data },
    async logout() { await http.post('/accounts/logout/'); this.clear() },
    clear() { this.key = ''; this.me = null },
  },
})
