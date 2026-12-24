import axios from 'axios'
import pinia from '../stores'
import { useAccountsStore } from '../stores/accounts'
export const http = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1', timeout: 12000 })
http.interceptors.request.use(config => {
  const key = useAccountsStore(pinia).key
  if (key) config.headers.Authorization = `Token ${key}`
  return config
})
http.interceptors.response.use(r => r, e => {
  const accounts = useAccountsStore(pinia)
  if (e.response?.status === 401 && accounts.key && e.config?.headers?.Authorization === `Token ${accounts.key}`) {
    accounts.clear()
  }
  return Promise.reject(e)
})
export function errorMessage(error) {
  const data = error.response?.data
  if (!data) return '서버에 연결할 수 없습니다. 백엔드를 실행하세요.'
  if (data.code === 'NOT_IMPLEMENTED') return `${data.feature}: ${data.owner}님 구현 예정 영역입니다.`
  return data.detail || Object.entries(data).map(([k,v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`).join(' / ')
}
