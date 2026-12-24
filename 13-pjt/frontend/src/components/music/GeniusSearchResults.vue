<script setup>
// 우리 곡이 적을 때 함께 보여 주는 Genius 결과. '담기'를 누르면 서버가 우리 곡으로 추가한 뒤 select로 넘깁니다.
import { ref, watch } from 'vue'
import { http, errorMessage } from '../../api/http'
const props = defineProps({
  tracks: { type: Array, default: () => [] },
  unavailable: Boolean,
  query: { type: String, required: true },
  selectedIds: { type: Array, default: () => [] },
})
const emit = defineEmits(['select'])
const adding = ref(null)
const added = ref({})
const error = ref('')
watch(() => props.tracks, () => { added.value = {}; error.value = '' })

const isSelected = track => props.selectedIds.includes(added.value[track.genius_id]?.id)

async function add(track) {
  if (adding.value) return
  error.value = ''
  const saved = added.value[track.genius_id]
  if (saved) return emit('select', saved)
  adding.value = track.genius_id
  try {
    // 곡 정보·미리듣기를 찾고 분위기를 분석하느라 5초쯤 걸림
    const { data } = await http.post('/tracks/genius/', { genius_id: track.genius_id }, { timeout: 40000 })
    added.value[track.genius_id] = data
    emit('select', data)
  } catch (e) { error.value = errorMessage(e) } finally { adding.value = null }
}
</script>

<template>
  <div v-if="tracks.length" class="mt-3">
    <h3 class="h6">Genius에서 더 찾은 곡</h3>
    <p class="small mb-1">담으면 곡의 분위기를 분석해 추천에 함께 써요. 5초쯤 걸려요.</p>
    <p v-if="error" class="alert alert-danger my-2" role="alert">{{ error }}</p>
    <div class="search-results">
      <article v-for="track in tracks" :key="track.genius_url" class="track-card">
        <div class="track-cover"><img v-if="track.cover_url" :src="track.cover_url" alt="" loading="lazy"></div>
        <div class="track-body">
          <div class="track-title">{{ track.title }}</div>
          <div class="track-artist">{{ track.artist }}</div>
          <a :href="track.genius_url" class="track-source" target="_blank" rel="noopener noreferrer">Genius 곡 정보</a>
        </div>
        <button type="button" class="btn btn-outline-primary btn-sm text-nowrap"
          :disabled="Boolean(adding) || isSelected(track)"
          :aria-label="`${track.title} ${isSelected(track) ? '담음' : '좋아하는 곡에 담기'}`" @click="add(track)">
          {{ adding === track.genius_id ? '분석 중…' : isSelected(track) ? '담음' : '담기' }}
        </button>
      </article>
    </div>
    <p class="visually-hidden" role="status">{{ adding ? '곡의 분위기를 분석하고 있어요.' : '' }}</p>
  </div>
  <p v-else-if="unavailable" class="mt-3 mb-0" role="status">
    Genius 검색이 응답하지 않았어요.
    <a :href="`https://genius.com/search?q=${encodeURIComponent(query)}`" target="_blank" rel="noopener noreferrer">Genius 사이트에서 검색</a>
  </p>
</template>
