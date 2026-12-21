<script setup>
import { ref, onMounted } from 'vue'
import { useCommunityStore } from '../stores/community'
import { errorMessage } from '../api/http'
const store=useCommunityStore(), error=ref(''), busy=ref(false), ordering=ref('-created_at')
async function load(){busy.value=true;error.value='';try{await store.list(ordering.value)}catch(e){error.value=errorMessage(e)}finally{busy.value=false}}
onMounted(load)
</script>
<template><section><h1 class="h3">공유 플레이리스트</h1><label for="ordering" class="form-label">정렬</label><select id="ordering" v-model="ordering" class="form-select mb-3" @change="load"><option value="-created_at">최신순</option><option value="-likes">좋아요순</option></select>
  <p v-if="error" class="alert alert-danger" role="alert">{{error}}</p><p v-else-if="busy" role="status">불러오는 중…</p><p v-else-if="!store.results.length">공개된 플레이리스트가 없습니다.</p>
  <article v-for="item in store.results" :key="item.id" class="card p-3 mb-3"><RouterLink :to="`/playlists/${item.id}`">{{item.title}}</RouterLink><span>좋아요 {{item.like_count}}</span></article>
</section></template>
