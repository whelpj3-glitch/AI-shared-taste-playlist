// 양우진/F04,F05: 컴포넌트는 이 경계로 그룹 API 사용.
import { defineStore } from 'pinia'
import { http } from '../api/http'
export const useGroupsStore = defineStore('groups', {
  state: () => ({ current: null }),
  actions: {
    async create(name) { return (await http.post('/groups/', { name })).data },
    async join(invite_code) { return (await http.post('/groups/members/', { invite_code })).data },
    async load(id) { this.current = (await http.get(`/groups/${id}/`)).data },
    async saveSeeds(id, track_ids) { return (await http.put(`/groups/${id}/seeds/`, { track_ids })).data },
  },
})
