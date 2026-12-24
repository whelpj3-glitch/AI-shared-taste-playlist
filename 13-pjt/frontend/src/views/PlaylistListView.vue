<script setup>
import { computed, ref, watch } from 'vue'
import { useAccountsStore } from '../stores/accounts'
import { useCommunityStore } from '../stores/community'
import { errorMessage } from '../api/http'
import PlaylistResults from '../components/community/PlaylistResults.vue'
import Art from '../design/Art.vue'

const community = useCommunityStore()
const accounts = useAccountsStore()
const view = computed(() => accounts.me?.playlist_view ?? 'cards')
const savingView = ref(false)
const viewError = ref('')
const error = ref('')
const ordering = ref('-created_at')
const page = ref(1)
const data = ref(null)
const mood = ref('')
const availableMoods = ref([])

watch(() => accounts.key, () => { viewError.value = '' })

async function changeView(mode) {
  if (!accounts.me || savingView.value || mode === view.value) return
  const key = accounts.key
  savingView.value = true
  viewError.value = ''
  try {
    await accounts.savePlaylistView(mode)
  } catch (e) {
    if (key === accounts.key) viewError.value = errorMessage(e)
  } finally {
    savingView.value = false
  }
}

function filterByMood(tag) {
  mood.value = tag
  page.value = 1
}

watch([ordering, page, mood], async ([sort, number, tag], _, onCleanup) => {
  const request = new AbortController()
  onCleanup(() => request.abort())
  data.value = null
  error.value = ''
  try {
    const result = await community.list(sort, number, request.signal, tag)
    if (request.signal.aborted) return
    data.value = result
    availableMoods.value = result.available_moods
  } catch (e) {
    if (!request.signal.aborted) error.value = errorMessage(e)
  }
}, { immediate: true })
</script>

<template>
  <section>
    <div class="page-top">
      <div class="page-title"><Art name="share" floating /><h1 class="h3">공유 플레이리스트</h1></div>
      <div class="d-flex align-items-center gap-2">
        <label for="ordering">정렬</label>
        <select id="ordering" v-model="ordering" class="form-select" @change="page = 1">
          <option value="-created_at">최신순</option>
          <option value="-likes">좋아요순</option>
        </select>
      </div>
    </div>
    <div v-if="accounts.me" class="d-flex flex-wrap gap-2 mb-3" role="group" aria-label="공유 플레이리스트 보기 방식">
      <button v-for="[mode, label] in [['cards', '카드형'], ['cds', 'CD 진열형']]" :key="mode"
        type="button" class="btn btn-sm" :class="view === mode ? 'btn-primary' : 'btn-outline-secondary'"
        :aria-pressed="view === mode" :disabled="savingView" @click="changeView(mode)">{{ label }}</button>
    </div>
    <p v-if="viewError" class="alert alert-danger" role="alert">{{ viewError }}</p>
    <div v-if="availableMoods.length" class="d-flex flex-wrap gap-2 mb-3" role="group" aria-label="분위기로 필터링">
      <button v-for="tag in ['', ...availableMoods]" :key="tag" type="button" class="btn btn-sm rounded-pill"
        :class="mood === tag ? 'btn-primary' : 'btn-outline-secondary'" :aria-pressed="mood === tag"
        @click="filterByMood(tag)">{{ tag || '전체' }}</button>
    </div>
    <p v-if="error" class="alert alert-danger" role="alert">{{ error }}</p>
    <PlaylistResults v-else-if="data" :data="data" :page="page" :view="view" filterable :selected-mood="mood"
      :empty="mood ? '이 분위기의 공유 플레이리스트가 없습니다.' : '공개된 플레이리스트가 없습니다.'"
      @change-page="page = $event" @select-mood="filterByMood" />
    <p v-else role="status">불러오는 중…</p>
    <a v-if="data?.results.length" class="small text-secondary" href="/playlist-covers/credits.html">커버 이미지 출처</a>
  </section>
</template>
