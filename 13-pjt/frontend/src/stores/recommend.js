// 정진혁/F06-F08: 그룹 방은 generate와 result 계약만 사용.
import { defineStore } from 'pinia'
import { http } from '../api/http'
export const useRecommendStore = defineStore('recommend', {
  state: () => ({ result: null, draft: '' }),  // draft: 홈에서 적은 문장. 로그인하고 돌아와도 추천 화면에 채워짐
  actions: {
    // AI가 이유를 쓰는 동안 기다리도록 기본(12초)보다 길게
    // 상황 추천은 AI가 곡을 고른 뒤 없는 곡을 찾아 추가하므로 더 오래 걸림
    async solo(body) { return (await http.post('/recommendations/solo/', body, { timeout: 90000 })).data },
    async localGroup(groupId, people, tuning) {
      return (await http.post(`/groups/${groupId}/recommendations/local/`, { people, ...tuning }, { timeout: 40000 })).data
    },
    async generate(groupId, body) { this.result = null; this.result = (await http.post(`/groups/${groupId}/recommendations/`, body, { timeout: 40000 })).data; return this.result },
  },
})
