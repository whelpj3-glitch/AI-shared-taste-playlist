<script setup>
import { computed, ref, useId } from 'vue'
import { usePlayerStore } from '../../stores/player'
import TasteMark from '../../design/TasteMark.vue'
// queue를 주면 이 곡부터 목록 순서대로 이어서 재생합니다.
const props = defineProps({ track: { type: Object, required: true }, selectable: Boolean, selected: Boolean, queue: { type: Array, default: undefined }, queueLabel: { type: String, default: undefined } })
defineEmits(['select'])
const player = usePlayerStore()
const current = computed(() => player.track?.id === props.track.id)
const on = computed(() => current.value && player.on)
const optionsId = useId()
const optionsOpen = computed(() => player.sourceChoice === optionsId)
const coverButton = ref(null)
const itunesPreview = computed(() => /^https?:\/\//i.test(props.track.preview_url ?? ''))
const youtubeId = computed(() => {
  const playedId = current.value ? player.triedVideos.at(-1) : ''
  return [playedId, props.track.youtube_id].find(id => /^[A-Za-z0-9_-]{11}$/.test(id ?? ''))
})
const youtubeHref = computed(() => youtubeId.value
  ? `https://www.youtube.com/watch?v=${youtubeId.value}`
  : `https://www.youtube.com/results?search_query=${encodeURIComponent(`${props.track.title} ${props.track.artist}`)}`)
const itunesAction = computed(() => on.value && player.source === 'itunes'
  ? 'iTunes 미리듣기 멈추기' : 'iTunes 30초 미리듣기')
const playbackAction = computed(() => {
  if (props.queue) return '재생 옵션'
  if (current.value && player.videoUsesNativeControls) return 'YouTube 플레이어로 이동'
  return on.value ? '멈추기' : '듣기'
})
const failedCover = ref('')
const cover = computed(() => props.track.cover_url?.replace('600x600', '300x300') || '')

function onCoverClick() {
  if (!props.queue) return player.toggle(props.track)
  player.sourceChoice = optionsOpen.value ? '' : optionsId
}

function selectItunes() {
  player.sourceChoice = ''
  coverButton.value?.focus({ preventScroll: true })
  return player.toggleItunes(props.track, props.queue, props.queueLabel)
}
</script>
<template>
  <article class="track-card" :class="{ 'is-current': current }">
    <button ref="coverButton" type="button" class="track-cover" :aria-label="`${track.title} ${playbackAction}`"
      :aria-expanded="queue ? optionsOpen : undefined" :aria-controls="optionsOpen ? optionsId : undefined"
      :disabled="!queue && current && player.loading" @click="onCoverClick">
      <img v-if="cover && cover !== failedCover" :key="cover" :src="cover" :alt="`${track.title} 앨범 커버`"
        loading="lazy" @error="failedCover = $event.target.getAttribute('src')">
      <TasteMark v-else :seed="track.id" />
      <svg class="play" viewBox="0 0 16 16" aria-hidden="true"><path :d="on && !queue ? 'M3 2h4v12H3zM9 2h4v12H9z' : 'M4 1.5v13l10-6.5z'" /></svg>
      <span v-if="current" class="bar" :style="{ width: `${player.progress * 100}%` }" />
    </button>
    <div class="track-body">
      <div class="track-title">{{ track.title }}</div>
      <div class="track-artist">{{ track.artist }}</div>
      <div v-if="$slots.default" class="why"><slot /></div>
      <div v-if="queue && optionsOpen" :id="optionsId" class="d-flex flex-wrap gap-2 mt-2">
        <a class="btn btn-outline-primary btn-sm rounded-pill" :href="youtubeHref" target="_blank" rel="noopener noreferrer"
          :aria-label="`${youtubeId ? 'YouTube에서 보기' : 'YouTube에서 곡 검색'} (새 탭)`">
          {{ youtubeId ? 'YouTube에서 보기' : 'YouTube에서 곡 검색' }}
        </a>
        <button v-if="itunesPreview" type="button" class="btn btn-outline-secondary btn-sm rounded-pill"
          @click="selectItunes">{{ itunesAction }}</button>
      </div>
      <div v-if="current && player.source === 'youtube' && !player.videoBlocked" class="track-source">미리보기: YouTube</div>
      <div v-else-if="current && player.source === 'itunes'" class="track-source">30초 미리듣기: iTunes</div>
      <div v-else-if="current && player.source === 'jamendo'" class="track-source">음원: Jamendo <a v-if="/^https?:\/\//.test(track.license||'')" :href="track.license" target="_blank" rel="noopener noreferrer">라이선스</a></div>
      <a v-if="/^https:\/\/(?:www\.)?genius\.com\//.test(track.genius_url || '')" class="track-source"
        :href="track.genius_url" target="_blank" rel="noopener noreferrer">Genius 곡 정보</a>
    </div>
    <button v-if="selectable" type="button" class="btn btn-outline-primary btn-sm text-nowrap" :disabled="selected"
      :aria-label="`${track.title} ${selected ? '담음' : '좋아하는 곡에 담기'}`" @click="$emit('select', track)">{{ selected ? '담음' : '담기' }}</button>
  </article>
</template>
