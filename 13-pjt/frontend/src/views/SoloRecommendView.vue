<script setup>
import { computed, ref } from 'vue'
import TrackSearch from '../components/music/TrackSearch.vue'
import RecommendPanel from '../components/recommend/RecommendPanel.vue'
import Art from '../design/Art.vue'
import { useRecommendStore } from '../stores/recommend'

const recommend = useRecommendStore()

const people = ref([{ id: 0, name: '', tracks: [] }])
const activeId = ref(0)
const mood = ref({ mood_text: recommend.draft, tags: [] })
recommend.draft = ''
const error = ref('')
let nextId = 1

const nameFor = (person, index) => index === 0 ? '나' : person.name.trim() || `친구 ${index}`
const activeName = computed(() => {
  const index = people.value.findIndex(person => person.id === activeId.value)
  return nameFor(people.value[index], index)
})
const activeIds = computed(() => people.value.find(person => person.id === activeId.value).tracks.map(track => track.id))
const participants = computed(() => people.value.map((person, index) => ({
  name: nameFor(person, index),
  track_ids: person.tracks.map(track => track.id),
})))
const missingTracks = computed(() => participants.value
  .filter(person => person.track_ids.length < 3)
  .map(person => person.name === '나'
    ? `내 곡을 ${3 - person.track_ids.length}곡 더 담아야 해요.`
    : `${person.name}님이 ${3 - person.track_ids.length}곡 더 담아야 해요.`))

function activate(id) {
  activeId.value = id
  error.value = ''
}

function addPerson() {
  if (people.value.length >= 6) return
  const id = nextId++
  people.value.push({ id, name: '', tracks: [] })
  activate(id)
}

function removePerson(id) {
  if (id === 0) return
  people.value = people.value.filter(person => person.id !== id)
  if (activeId.value === id) activate(0)
}

function select(track) {
  const person = people.value.find(item => item.id === activeId.value)
  if (person.tracks.some(item => item.id === track.id)) return
  if (person.tracks.length >= 5) {
    error.value = '한 사람당 최대 5곡까지 담을 수 있습니다.'
    return
  }
  person.tracks.push(track)
  error.value = ''
}

function removeTrack(person, id) {
  person.tracks = person.tracks.filter(track => track.id !== id)
  if (person.id === activeId.value) error.value = ''
}
</script>

<template>
  <section class="solo stack">
    <div class="solo-head">
      <div class="page-title"><Art name="solo" floating /><div><h1 class="h3">노래 추천받기</h1>
      <p class="mb-0 mt-1 text-secondary">지금 상황을 한 문장으로 적으면 최대 20곡을 추천해 드려요. 좋아하는 곡이나 친구의 취향을 담으면 함께 반영됩니다.</p></div></div>
    </div>
    <RecommendPanel v-model:mood="mood" :solo-people="participants" :ready="Boolean(mood.mood_text.trim()) || !missingTracks.length"
      :readiness-message="`${missingTracks.join(' ')} 상황을 문장으로 입력하면 곡 없이도 생성할 수 있어요.`">
      <div class="solo-people stack">
        <section v-for="(person, index) in people" :key="person.id" class="card p-4" :class="{ 'border-primary': people.length > 1 && person.id === activeId }">
          <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-2">
            <h2 class="h5 mb-0">{{ nameFor(person, index) }}</h2>
            <div v-if="people.length > 1" class="d-flex flex-wrap gap-2">
              <button type="button" class="btn btn-sm btn-outline-primary" :aria-pressed="person.id === activeId"
                @click="activate(person.id)">
                {{ person.id === activeId ? '곡 담는 중' : '이 사람에게 곡 담기' }}
              </button>
              <button v-if="index" type="button" class="btn btn-sm btn-outline-secondary"
                :aria-label="`${nameFor(person, index)} 삭제`" @click="removePerson(person.id)">삭제</button>
            </div>
          </div>
          <div v-if="index" class="mb-3">
            <label :for="`solo-name-${person.id}`" class="form-label">이름 (선택)</label>
            <input :id="`solo-name-${person.id}`" v-model="person.name" maxlength="30" class="form-control" :placeholder="`친구 ${index}`">
          </div>
          <h3 class="h6">담은 곡 ({{ person.tracks.length }}/5)</h3>
          <ul v-if="person.tracks.length" class="picked mb-0">
            <li v-for="track in person.tracks" :key="track.id">
              <span>{{ track.title }} · {{ track.artist }}</span>
              <button type="button" class="btn btn-link btn-sm" :aria-label="`${track.title} 빼기`" @click="removeTrack(person, track.id)">빼기</button>
            </li>
          </ul>
          <p v-else class="text-secondary mb-0">곡을 추가하거나 상황만 입력해도 돼요.</p>
        </section>
        <button v-if="people.length < 6" type="button" class="btn btn-outline-primary add-person" @click="addPerson">+ 사람 추가</button>
      </div>
      <div>
        <p v-if="people.length > 1" class="fw-semibold mb-2" aria-live="polite">{{ activeName }} · 곡 담는 중</p>
        <p v-if="error" role="alert" class="alert alert-danger">{{ error }}</p>
        <TrackSearch :selected-ids="activeIds" @select="select" />
      </div>
    </RecommendPanel>
  </section>
</template>
