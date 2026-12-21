// 양우진/F10,F11
import { defineStore } from 'pinia'
import { http } from '../api/http'
export const useCommunityStore = defineStore('community', {
  state: () => ({ results: [], detail: null }),
  actions: {
    async list(ordering = '-created_at', page = 1) { const { data } = await http.get('/playlists/', { params: { ordering, page } }); this.results = data.results },
    async load(id) { this.detail = (await http.get(`/playlists/${id}/`)).data },
    async publish(id, is_public) { return (await http.patch(`/playlists/${id}/`, { is_public })).data },
    async comment(id, content) { return (await http.post(`/playlists/${id}/comments/`, { content })).data },
    async like(id) { return (await http.post(`/playlists/${id}/likes/`)).data },
  },
})
