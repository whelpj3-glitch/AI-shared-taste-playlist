<script setup>
import TasteMark from '../../design/TasteMark.vue'
import PlaylistCover from './PlaylistCover.vue'
import PlaylistCdShelf from './PlaylistCdShelf.vue'
defineProps({
  data: { type: Object, required: true },
  page: { type: Number, required: true },
  empty: { type: String, required: true },
  filterable: Boolean,
  view: { type: String, default: 'cards' },
  selectedMood: { type: String, default: '' },
})
defineEmits(['change-page', 'select-mood'])
</script>

<template>
  <p v-if="!data.results.length">{{ empty }} <RouterLink :to="{ name: 'solo' }">플레이리스트 만들러 가기</RouterLink></p>
  <PlaylistCdShelf v-else-if="filterable && view === 'cds'" :items="data.results" :selected-mood="selectedMood"
    @select-mood="$emit('select-mood', $event)" />
  <ul v-else class="playlist-items" :class="{ 'playlist-items--cards': filterable }">
    <li v-for="item in data.results" :key="item.id" class="card">
      <PlaylistCover v-if="filterable" :title="item.title" :tags="item.mood_tags" :seed="item.id" />
      <TasteMark v-else :seed="item.id" />
      <div class="playlist-info">
        <RouterLink class="stretched-link" :to="{ name: 'playlist', params: { id: item.id } }">{{ item.title }}</RouterLink>
        <div v-if="filterable" class="playlist-meta d-flex flex-wrap gap-2 align-items-center">
          <button v-for="tag in item.mood_tags" :key="tag" type="button" class="btn btn-sm rounded-pill playlist-tag"
            :class="selectedMood === tag ? 'btn-primary' : 'btn-outline-secondary'" :aria-pressed="selectedMood === tag"
            @click="$emit('select-mood', tag)">{{ tag }}</button>
          <span>좋아요 {{ item.like_count }}</span>
        </div>
        <div v-else class="playlist-meta"><template v-if="item.mood_tags.length">{{ item.mood_tags.join(', ') }} · </template>좋아요 {{ item.like_count }}</div>
      </div>
    </li>
  </ul>
  <nav v-if="data.previous || data.next" class="d-flex align-items-center gap-2" aria-label="페이지 탐색">
    <button type="button" class="btn btn-outline-secondary" :disabled="!data.previous" @click="$emit('change-page', page - 1)">이전</button>
    <span>{{ page }}페이지</span>
    <button type="button" class="btn btn-outline-secondary" :disabled="!data.next" @click="$emit('change-page', page + 1)">다음</button>
  </nav>
</template>
