<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAccountsStore } from '../stores/accounts'
import { useCommunityStore } from '../stores/community'
import { useGroupsStore } from '../stores/groups'
import { errorMessage, http } from '../api/http'
import PlaylistResults from '../components/community/PlaylistResults.vue'

const accounts = useAccountsStore()
const groups = useGroupsStore()
const community = useCommunityStore()
const route = useRoute()
const router = useRouter()
const genres = ref([])
watch(() => accounts.me?.favorite_genres, saved => {
  genres.value = [...(saved ?? [])]
}, { immediate: true })
const available = ref([])
const genreError = ref('')
const message = ref('')
const saving = ref(false)
const options = computed(() => [...new Set([...available.value, ...(accounts.me?.favorite_genres ?? [])])])

const tabs = [
  { id: 'genres', label: '내 장르' },
  { id: 'groups', label: '내 그룹' },
  { id: 'playlists', label: '저장한 플레이리스트' },
]
const tab = computed(() => tabs.find(item => item.id === route.query.tab)?.id ?? 'genres')
const page = ref(1)
const data = ref(null)
const listError = ref('')

onMounted(async () => {
  try {
    available.value = (await http.get('/genres/')).data
  } catch (e) {
    genreError.value = errorMessage(e)
  }
})

watch(tab, () => { page.value = 1 }, { flush: 'sync' })

watch([tab, page], async ([section, number], _, onCleanup) => {
  data.value = null
  listError.value = ''
  if (section === 'genres') return

  const request = new AbortController()
  onCleanup(() => request.abort())
  try {
    const result = section === 'groups'
      ? await groups.mine(request.signal)
      : await community.mine(number, request.signal)
    if (!request.signal.aborted) data.value = result
  } catch (e) {
    if (!request.signal.aborted) listError.value = errorMessage(e)
  }
}, { immediate: true })

function openTab(id) {
  if (tab.value === id) return
  return router.replace({ query: { ...route.query, tab: id === 'genres' ? undefined : id } })
}

async function save() {
  saving.value = true
  genreError.value = ''
  message.value = ''
  try {
    await accounts.saveGenres(genres.value)
    message.value = '취향을 저장했습니다.'
  } catch (e) {
    genreError.value = errorMessage(e)
  } finally {
    saving.value = false
  }
}
import Art from '../design/Art.vue'
</script>

<template>
  <section>
    <div class="page-title"><Art name="face-3" floating /><h1 class="h3">{{ accounts.me?.nickname || accounts.me?.username }}님의 마이페이지</h1></div>
    <div class="me mt-4">
    <nav class="me-tabs" aria-label="마이페이지 메뉴">
      <button v-for="item in tabs" :key="item.id" type="button" class="btn btn-outline-primary"
        :class="{ active: tab === item.id }" :aria-pressed="tab === item.id" @click="openTab(item.id)">
        {{ item.label }}
      </button>
    </nav>

    <form v-if="tab === 'genres'" class="card p-4" @submit.prevent="save">
      <h2 class="h5">내 장르</h2>
      <fieldset class="mb-3" :disabled="saving">
        <legend class="fs-6">선호 장르 1~3개</legend>
        <div v-for="(genre, index) in options" :key="genre" class="form-check form-check-inline">
          <input :id="`genre-${index}`" v-model="genres" class="form-check-input" type="checkbox" :value="genre"
            :disabled="genres.length >= 3 && !genres.includes(genre)">
          <label :for="`genre-${index}`" class="form-check-label">{{ genre }}</label>
        </div>
        <p v-if="!options.length" class="mb-0">선택할 수 있는 장르가 없습니다.</p>
      </fieldset>
      <p v-if="genreError" class="alert alert-danger" role="alert">{{ genreError }}</p>
      <p v-if="message" role="status">{{ message }}</p>
      <button type="submit" class="btn btn-primary" :disabled="saving || !genres.length">설문 저장</button>
    </form>

    <section v-else>
      <h2 class="h5">{{ tab === 'groups' ? '내 그룹' : '저장한 플레이리스트' }}</h2>
      <p v-if="listError" class="alert alert-danger" role="alert">{{ listError }}</p>
      <p v-else-if="!data" role="status">불러오는 중…</p>
      <template v-else-if="tab === 'groups'">
        <p v-if="!data.length">참여한 그룹이 없습니다. <RouterLink to="/">그룹 만들러 가기</RouterLink></p>
        <ul v-else class="group-items">
          <li v-for="group in data" :key="group.id" class="card">
            <RouterLink class="stretched-link" :to="{ name: 'group', params: { id: group.id } }">{{ group.name }}</RouterLink>
            <span class="text-secondary">{{ group.member_count }}명</span>
          </li>
        </ul>
      </template>
      <PlaylistResults v-else :data="data" :page="page" empty="저장한 플레이리스트가 없습니다." @change-page="page = $event" />
    </section>
    </div>
  </section>
</template>
