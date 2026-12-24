// 공통: Notion 화면을 최초 한 번에 등록. 각자 이 파일에 기능을 계속 추가하지 않습니다.
import { createRouter, createWebHistory } from 'vue-router'
import pinia from '../stores'
import { useAccountsStore } from '../stores/accounts'
const router = createRouter({ history: createWebHistory(), routes: [
  { path: '/', name: 'home', component: () => import('../views/HomeView.vue') },
  { path: '/login', name: 'login', component: () => import('../views/LogInView.vue') },
  { path: '/signup', name: 'signup', component: () => import('../views/SignUpView.vue') },
  { path: '/solo', name: 'solo', component: () => import('../views/SoloRecommendView.vue'), meta: { requiresAuth: true } },
  { path: '/groups/:id', name: 'group', component: () => import('../views/GroupRoomView.vue'), meta: { requiresAuth: true } },
  { path: '/playlists', name: 'playlists', component: () => import('../views/PlaylistListView.vue') },
  { path: '/playlists/:id', name: 'playlist', component: () => import('../views/PlaylistDetailView.vue') },
  { path: '/me', name: 'me', component: () => import('../views/MyPageView.vue'), meta: { requiresAuth: true } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
] })
router.beforeEach(async to => {
  const accounts = useAccountsStore(pinia)
  await accounts.restore()
  const invite = to.name === 'home' && typeof to.query.invite === 'string' && to.query.invite.trim() && to.query.invite.length <= 32
  if ((to.meta.requiresAuth || invite) && !accounts.key) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
})
export default router
