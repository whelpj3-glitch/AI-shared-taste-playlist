<script setup>
import { computed } from 'vue'
import { usePlayerStore } from '../../stores/player'
import CassetteTape from './CassetteTape.vue'
const props = defineProps({ tracks: { type: Array, required: true }, label: { type: String, required: true } })
const player = usePlayerStore()
// 이 목록을 듣는 중인지: 지금 재생 목록이 같은 곡들로 되어 있으면 참
const mine = computed(() => Boolean(player.track) && player.queue.length === props.tracks.length
  && player.queue.every((track, i) => track.id === props.tracks[i].id))
const playing = computed(() => mine.value && player.on)
const playbackLabel = computed(() => {
  if (!mine.value) return `전체 재생 · ${props.tracks.length}곡`
  if (player.videoUsesNativeControls) return 'YouTube 플레이어로 이동'
  return playing.value ? '멈추기' : '이어 듣기'
})
</script>
<template>
  <div class="play-all">
    <CassetteTape :label="label" :spinning="playing" :wound="mine ? player.wound : 0" />
    <button v-if="tracks.length" type="button" class="btn btn-primary" :disabled="mine && player.loading"
      @click="player.toggle(mine ? player.track : tracks[0], tracks, label)">
      {{ playbackLabel }}
    </button>
    <p v-else class="text-secondary mb-0">미리들을 수 있는 곡이 없습니다.</p>
  </div>
</template>
