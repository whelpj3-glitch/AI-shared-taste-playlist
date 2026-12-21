<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAccountsStore } from './stores/accounts'
import { errorMessage } from './api/http'
const accounts = useAccountsStore(), router = useRouter(), error = ref('')
async function logout() { try { await accounts.logout(); router.push('/') } catch(e) { error.value = errorMessage(e) } }
</script>
<template>
  <header class="navbar bg-white border-bottom"><nav class="container gap-3" aria-label="주 메뉴">
    <RouterLink class="navbar-brand" to="/">Mood Together</RouterLink>
    <div class="d-flex gap-3 align-items-center"><RouterLink to="/playlists">공유 플레이리스트</RouterLink><RouterLink to="/me">마이페이지</RouterLink>
      <button v-if="accounts.key" class="btn btn-outline-secondary btn-sm" @click="logout">로그아웃</button><RouterLink v-else to="/login">로그인</RouterLink>
    </div>
  </nav></header>
  <main class="container py-5">
    <p class="text-secondary">AI 기반 취향·분위기 맞춤 플레이리스트 추천 서비스</p>
    <p class="alert alert-info">협업용 스켈레톤입니다. 회원·설문·곡 검색은 연결되어 있으며, 그룹·추천·커뮤니티 로직은 담당자가 구현할 자리입니다.</p>
    <p v-if="error" class="alert alert-danger" role="alert">{{ error }}</p><RouterView />
  </main>
</template>
