<script setup>
import { ref } from 'vue'
import { useMusicStore } from '../../stores/music'
import { errorMessage } from '../../api/http'
import TrackCard from './TrackCard.vue'
defineEmits(['select'])
const music=useMusicStore(), q=ref(''), busy=ref(false), error=ref(''), searched=ref(false)
async function search(){ busy.value=true;error.value='';try{await music.search(q.value);searched.value=true}catch(e){error.value=errorMessage(e)}finally{busy.value=false} }
</script>
<template><section class="card p-4"><h2 class="h5">좋아하는 곡 검색</h2>
  <form class="d-flex gap-2 mb-3" @submit.prevent="search"><label for="track-q" class="visually-hidden">곡·아티스트</label><input id="track-q" v-model="q" class="form-control" maxlength="100" placeholder="곡명 또는 아티스트" required><button class="btn btn-outline-primary text-nowrap" :disabled="busy">검색</button></form>
  <p v-if="error" class="alert alert-danger" role="alert">{{error}}</p><p v-if="busy" role="status">검색 중…</p><p v-else-if="searched&&!music.results.length">검색 결과가 없습니다.</p>
  <TrackCard v-for="track in music.results" :key="track.id" :track="track" selectable @select="$emit('select',$event)" />
</section></template>
