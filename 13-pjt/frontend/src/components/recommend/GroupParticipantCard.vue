<script setup>
import { ref } from 'vue'
import TrackSearch from '../music/TrackSearch.vue'
import MoodFields from './MoodFields.vue'

defineProps({ number: { type: Number, required: true } })
const person = defineModel({ type: Object, required: true })
defineEmits(['remove'])
const error = ref('')

function select(track) {
  if (person.value.tracks.some(item => item.id === track.id)) return
  if (person.value.tracks.length === 5) {
    error.value = '최대 5곡까지 담을 수 있습니다.'
    return
  }
  person.value.tracks.push(track)
  error.value = ''
}

function removeTrack(id) {
  person.value.tracks = person.value.tracks.filter(track => track.id !== id)
  error.value = ''
}
</script>

<template>
  <section class="card p-4">
    <div class="d-flex justify-content-between align-items-center mb-3">
      <h2 class="h5 mb-0">{{ number }}번째 사람</h2>
      <button type="button" class="btn btn-outline-secondary btn-sm" @click="$emit('remove')">사람 빼기</button>
    </div>
    <TrackSearch :selected-ids="person.tracks.map(track => track.id)" @select="select" />
    <section class="mt-3">
      <h3 class="h6">담은 곡 ({{ person.tracks.length }}/5)</h3>
      <p v-if="error" role="alert" class="text-danger">{{ error }}</p>
      <ul v-if="person.tracks.length" class="picked">
        <li v-for="track in person.tracks" :key="track.id">
          <span>{{ track.title }} · {{ track.artist }}</span>
          <button class="btn btn-link btn-sm" type="button" :aria-label="`${track.title} 빼기`" @click="removeTrack(track.id)">빼기</button>
        </li>
      </ul>
    </section>
    <section class="mt-3">
      <h3 class="h6">듣고 싶은 분위기</h3>
      <MoodFields v-model="person.mood" />
    </section>
  </section>
</template>
