<script setup>
import { computed, ref, watch, watchEffect } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAccountsStore } from './stores/accounts'
import { useDesignStore } from './design/store'
import { pageOf } from './design/options'
import DesignPicker from './design/DesignPicker.vue'
import CassetteDeck from './components/music/CassetteDeck.vue'
import { usePlayerStore } from './stores/player'
import { errorMessage } from './api/http'
const accounts = useAccountsStore(), design = useDesignStore(), player = usePlayerStore(), route = useRoute(), router = useRouter(), error = ref('')
const page = computed(() => pageOf(route.name))
const isHome = computed(() => route.name === 'home')
const loggingOut = ref(false)
watch([() => accounts.key, () => accounts.me?.id], ([key]) => {
  design.useAccount(key, accounts.me)
}, { immediate: true, flush: 'sync' })
watch(() => accounts.key, key => {
  if (!key && !loggingOut.value) {
    player.stop()
    if (route.meta.requiresAuth) router.replace({ name: 'login', query: { redirect: route.fullPath } })
  }
})
// 색감은 배경과 상단 메뉴까지 바뀌도록 <html>에 적용
watchEffect(() => {
  const theme = design.theme
  document.documentElement.dataset.theme = theme.id
  document.documentElement.dataset.bsTheme = theme.dark ? 'dark' : 'light'
})
async function logout() {
  if (loggingOut.value) return
  loggingOut.value = true
  error.value = ''
  try {
    await accounts.logout()
    player.stop()
    await router.push('/')
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loggingOut.value = false
  }
}
</script>
<template>
  <header v-if="!isHome" class="site-header"><div class="container">
    <RouterLink class="brand" to="/">Mood Together</RouterLink>
    <nav class="site-nav" aria-label="주 메뉴">
      <RouterLink to="/">홈</RouterLink><RouterLink to="/solo">노래 추천받기</RouterLink>
      <RouterLink to="/playlists">둘러보기</RouterLink><RouterLink to="/me">마이</RouterLink>
    </nav>
    <button v-if="accounts.key" class="btn btn-outline-secondary btn-sm" :disabled="loggingOut" @click="logout">로그아웃</button>
    <RouterLink v-else class="btn btn-outline-secondary btn-sm" to="/login">로그인</RouterLink>
  </div></header>
  <main class="container">
    <p v-if="!isHome && error" class="alert alert-danger" role="alert">{{ error }}</p>
    <p v-if="!isHome && design.saveError" class="alert alert-danger" role="alert">{{ design.saveError }}</p>
    <RouterView v-slot="{ Component }">
      <div :key="route.name" class="page" :data-page="page" :data-layout="design.layout(page).id"><component :is="Component" /></div>
    </RouterView>
  </main>
  <CassetteDeck />
  <DesignPicker v-if="!isHome" :page="page" />
</template>
