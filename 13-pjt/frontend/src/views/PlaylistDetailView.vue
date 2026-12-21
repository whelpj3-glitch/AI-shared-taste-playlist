<script setup>
import { ref, watch, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useCommunityStore } from '../stores/community'
import { useAccountsStore } from '../stores/accounts'
import { errorMessage } from '../api/http'
import TrackCard from '../components/music/TrackCard.vue'
import CommentList from '../components/community/CommentList.vue'
const route=useRoute(),store=useCommunityStore(),accounts=useAccountsStore(),error=ref(''),content=ref(''),busy=ref(false)
async function load(){store.detail=null;error.value='';try{await store.load(route.params.id)}catch(e){error.value=errorMessage(e)}}
async function act(action){busy.value=true;error.value='';try{await action();await load();content.value=''}catch(e){error.value=errorMessage(e)}finally{busy.value=false}}
onMounted(load);watch(()=>route.params.id,load)
</script>
<template><section><h1 class="h3">{{store.detail?.title||'플레이리스트 상세'}}</h1><p v-if="error" class="alert alert-danger" role="alert">{{error}}</p>
  <template v-if="store.detail"><div v-for="item in store.detail.tracks" :key="item.track.id"><TrackCard :track="item.track" /><p>{{item.reason}}</p></div>
    <button class="btn btn-outline-primary" :disabled="!accounts.key||busy" @click="act(()=>store.like(route.params.id))">좋아요 {{store.detail.like_count}}</button>
    <button v-if="store.detail.owner_id===accounts.me?.id" class="btn btn-outline-secondary ms-2" :disabled="busy" @click="act(()=>store.publish(route.params.id,!store.detail.is_public))">{{store.detail.is_public?'비공개로 전환':'커뮤니티에 공개'}}</button>
    <h2 class="h5 mt-4">댓글</h2><CommentList :comments="store.detail.comments" />
    <form @submit.prevent="act(()=>store.comment(route.params.id,content))"><label for="comment" class="form-label">댓글 내용</label><input id="comment" v-model="content" class="form-control mb-2" required maxlength="1000"><button class="btn btn-primary" :disabled="!accounts.key||busy">댓글 작성</button></form>
  </template>
</section></template>
