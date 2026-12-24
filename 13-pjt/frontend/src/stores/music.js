// 정진혁/F03,F09
import { defineStore } from 'pinia'
import { http } from '../api/http'
export const useMusicStore = defineStore('music', {
  state: () => ({ results: [], count: 0 }),
  actions: {
    async search(q, page = 1) { const { data } = await http.get('/tracks/', { params: { q, page, include_genius: '1' } }); this.results = data.results; this.count = data.count; return data },
  },
})
