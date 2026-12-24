<script setup>
// 화면 아래 재생 막대. 페이지를 옮겨도 계속 들립니다.
import { computed } from 'vue'
import { usePlayerStore } from '../../stores/player'
import CassetteTape from './CassetteTape.vue'
import YouTubePreview from './YouTubePreview.vue'
const player = usePlayerStore()
player.connect()
const youtubeLink = computed(() => player.videoId
  ? `https://www.youtube.com/watch?v=${player.videoId}`
  : `https://www.youtube.com/results?search_query=${encodeURIComponent(`${player.track.title} ${player.track.artist}`)}`)
</script>
<template>
  <section v-if="player.track && (player.videoId || player.videoBlocked)" class="youtube-preview" aria-label="YouTube 미리보기">
    <YouTubePreview v-if="!player.videoBlocked" :key="player.version"
      :video-id="player.videoId" :version="player.version" :title="player.track.title" />
    <div v-else class="youtube-unavailable">
      <p role="status">{{ player.message }}</p>
      <div class="d-flex flex-wrap gap-2">
        <a class="btn btn-primary" :href="youtubeLink" target="_blank" rel="noopener">
          {{ player.videoId ? 'YouTube에서 전체 곡 듣기' : 'YouTube에서 곡 검색' }}
        </a>
        <button v-if="player.track.preview_url" type="button" class="btn btn-outline-secondary"
          @click="player.fallbackAudio()">iTunes 30초 미리듣기</button>
      </div>
    </div>
  </section>
  <Transition name="design">
    <section v-if="player.track" class="deck" aria-label="재생 중인 곡">
      <CassetteTape :label="player.label" :spinning="player.on" :wound="player.wound" />
      <div class="deck-info">
        <strong>{{ player.track.title }}</strong>
        <span v-if="player.message && !player.videoBlocked" class="deck-message" role="status">{{ player.message }}</span>
        <span v-else-if="player.loading" role="status">{{ player.expandedSearch ? '재생 가능한 다른 영상 찾는 중…' : 'YouTube에서 곡 찾는 중…' }}</span>
        <span v-else>{{ player.track.artist }}<template v-if="player.queue.length > 1"> · {{ player.index + 1 }}/{{ player.queue.length }}</template></span>
      </div>
      <div class="deck-keys">
        <button v-if="player.queue.length > 1" type="button" aria-label="이전 곡" :disabled="player.index <= 0" @click="player.move(-1)"><svg viewBox="0 0 16 16"><path d="M3 2h2v12H3zM14 2v12L6 8z" /></svg></button>
        <button v-if="!player.videoBlocked && !player.videoUsesNativeControls" type="button" :aria-label="player.on ? '멈추기' : '이어 듣기'" :disabled="player.loading" @click="player.toggle(player.track)"><svg viewBox="0 0 16 16"><path :d="player.on ? 'M3 2h4v12H3zM9 2h4v12H9z' : 'M4 1.5v13l10-6.5z'" /></svg></button>
        <button v-if="player.queue.length > 1" type="button" aria-label="다음 곡" :disabled="player.index >= player.queue.length - 1" @click="player.move(1)"><svg viewBox="0 0 16 16"><path d="M11 2h2v12h-2zM2 2v12l8-6z" /></svg></button>
        <button type="button" aria-label="재생 끄기" @click="player.stop()"><svg viewBox="0 0 16 16"><path d="M3.4 2 8 6.6 12.6 2 14 3.4 9.4 8l4.6 4.6-1.4 1.4L8 9.4 3.4 14 2 12.6 6.6 8 2 3.4z" /></svg></button>
      </div>
      <span class="deck-bar" :style="{ width: `${player.progress * 100}%` }" />
    </section>
  </Transition>
</template>
