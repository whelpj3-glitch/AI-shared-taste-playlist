<script setup>
defineProps({ track: { type: Object, required: true }, selectable: Boolean })
defineEmits(['select'])
</script>
<template><article class="border rounded p-3 mb-2">
  <img v-if="track.cover_url" :src="track.cover_url" :alt="`${track.title} 커버`" width="56" height="56" class="me-3" loading="lazy">
  <strong>{{track.title}}</strong> · {{track.artist}}
  <audio v-if="track.preview_url" class="d-block mt-2" :src="track.preview_url" controls preload="none" />
  <a v-else-if="/^[a-zA-Z0-9_-]{11}$/.test(track.youtube_id || '')" :href="`https://www.youtube.com/watch?v=${track.youtube_id}`" target="_blank" rel="noopener noreferrer">YouTube에서 듣기</a>
  <button v-if="selectable" class="btn btn-outline-primary btn-sm ms-2" @click="$emit('select',track)">좋아하는 곡에 담기</button>
</article></template>
