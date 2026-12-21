// 정진혁/F06-F08: 그룹 방은 generate와 result 계약만 사용.
import { defineStore } from 'pinia'
import { http } from '../api/http'
export const useRecommendStore = defineStore('recommend', {
  state: () => ({ result: null }),
  actions: {
    async generate(groupId, body) { this.result = null; this.result = (await http.post(`/groups/${groupId}/recommendations/`, body)).data; return this.result },
  },
})
