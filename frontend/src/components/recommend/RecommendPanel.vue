<script setup>
// 정진혁 소유. 부모(GroupRoomView)는 양우진 소유. props/emits 계약을 유지하세요.
import { ref } from 'vue'
import { useRecommendStore } from '../../stores/recommend'
import { errorMessage, http } from '../../api/http'
import TrackCard from '../music/TrackCard.vue'
import { onMounted } from 'vue'
const props=defineProps({ groupId:{type:[String,Number],required:true}, ready:{type:Boolean,default:false} })
const emit=defineEmits(['generated'])
const store=useRecommendStore(), mood=ref(''), tags=ref([]), allowed=ref([]), busy=ref(false), error=ref('')
onMounted(async()=>{try{allowed.value=(await http.get('/tags/')).data}catch(e){error.value=errorMessage(e)}})
async function generate(){busy.value=true;error.value='';try{emit('generated',await store.generate(props.groupId,{mood_text:mood.value,tags:tags.value}))}catch(e){error.value=errorMessage(e)}finally{busy.value=false}}
</script>
<template><section class="card p-4 mt-3"><h2 class="h5">함께할 분위기</h2>
  <p v-if="!ready">2~6명 모두 3곡 이상 담으면 추천을 요청할 수 있습니다.</p>
  <form @submit.prevent="generate"><label for="mood-text" class="form-label">상황을 문장으로 입력</label><input id="mood-text" v-model="mood" class="form-control mb-3" maxlength="100" placeholder="비 오는 밤 드라이브">
  <label for="mood-tags" class="form-label">태그 (최대 3개)</label><select id="mood-tags" v-model="tags" multiple class="form-select mb-3"><option v-for="tag in allowed" :key="tag.id" :value="tag.name">{{tag.name}}</option></select>
  <button class="btn btn-primary" :disabled="busy||!ready||(!mood.trim()&&!tags.length)||tags.length>3">{{busy?'멤버 취향 섞는 중…':'플레이리스트 생성'}}</button></form>
  <p v-if="busy" role="status" class="mt-3 placeholder-glow"><span class="placeholder col-12"></span><span class="placeholder col-8"></span></p>
  <p v-if="error" class="alert alert-danger mt-3" role="alert">{{error}}</p>
  <div v-if="store.result"><p v-if="store.result.fallback" class="alert alert-warning mt-3">AI 설명 대신 기본 추천 결과를 표시합니다.</p>
    <p>멤버별 반영 비율: {{store.result.member_ratio}}</p>
    <div v-for="item in store.result.tracks" :key="item.track.id"><TrackCard :track="item.track" /><p>{{item.reason}} · {{item.contributors}}</p></div>
    <RouterLink :to="`/playlists/${store.result.playlist_id}`">저장된 플레이리스트 보기</RouterLink>
  </div>
</section></template>
