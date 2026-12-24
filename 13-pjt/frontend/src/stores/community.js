// 양우진/F10,F11
import { defineStore } from 'pinia'
import { http } from '../api/http'
export const useCommunityStore = defineStore('community', {
  actions: {
    async list(ordering, page, signal, mood) {
      return (await http.get('/playlists/', { params: { ordering, page, mood: mood || undefined }, signal })).data
    },
    async mine(page, signal) {
      return (await http.get('/playlists/mine/', { params: { page }, signal })).data
    },
    async load(id, signal) { return (await http.get(`/playlists/${id}/`, { signal })).data },
    async update(id, fields) { return (await http.patch(`/playlists/${id}/`, fields)).data },
    async remove(id) { await http.delete(`/playlists/${id}/`) },
    async comment(id, content) { return (await http.post(`/playlists/${id}/comments/`, { content })).data },
    async updateComment(id, commentId, content) {
      return (await http.patch(`/playlists/${id}/comments/${commentId}/`, { content })).data
    },
    async removeComment(id, commentId) {
      await http.delete(`/playlists/${id}/comments/${commentId}/`)
    },
    async like(id) { return (await http.post(`/playlists/${id}/likes/`)).data },
  },
})
