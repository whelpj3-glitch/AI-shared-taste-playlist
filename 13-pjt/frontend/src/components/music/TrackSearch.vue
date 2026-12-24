<script setup>
import { ref, useId } from 'vue'
import { useMusicStore } from '../../stores/music'
import { errorMessage } from '../../api/http'
import TrackCard from './TrackCard.vue'
import GeniusSearchResults from './GeniusSearchResults.vue'
defineProps({ selectedIds: { type: Array, default: () => [] } })
defineEmits(['select'])
const id = useId()
const music=useMusicStore(), q=ref(''), busy=ref(false), error=ref(''), searched=ref(false), results=ref([])
const external = ref([])
const geniusUnavailable = ref(false)
const lastQuery = ref('')
async function search() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  searched.value = false
  results.value = []
  external.value = []
  geniusUnavailable.value = false
  lastQuery.value = q.value.trim()
  try {
    const data = await music.search(lastQuery.value)
    results.value = data.results
    external.value = data.genius_results ?? []
    geniusUnavailable.value = Boolean(data.genius_unavailable)
    searched.value = true
  } catch (e) { error.value = errorMessage(e) }
  finally { busy.value = false }
}
</script>
<template><section class="card p-4"><h2 class="h5">좋아하는 곡 검색</h2>
  <form class="d-flex gap-2" @submit.prevent="search"><label :for="id" class="visually-hidden">곡·아티스트</label><input :id="id" v-model="q" class="form-control" maxlength="100" placeholder="곡명 또는 아티스트" required><button class="btn btn-primary text-nowrap" :disabled="busy">검색</button></form>
  <p v-if="error" class="alert alert-danger mt-3 mb-0" role="alert">{{error}}</p><p v-if="busy" role="status" class="mt-3 mb-0">검색 중…</p>
  <p v-else-if="searched && !results.length && !external.length && !geniusUnavailable" class="mt-3 mb-0">검색 결과가 없습니다. 영어 이름으로도 검색해 보세요.</p>
  <div v-if="results.length" class="search-results"><TrackCard v-for="track in results" :key="track.id" :track="track" selectable :selected="selectedIds.includes(track.id)" @select="$emit('select',$event)" /></div>
  <GeniusSearchResults :tracks="external" :unavailable="geniusUnavailable" :query="lastQuery" :selected-ids="selectedIds" @select="$emit('select',$event)" />
</section></template>
