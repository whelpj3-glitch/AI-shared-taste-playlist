<script setup>
// 양우진 소유. 정진혁은 TrackSearch/RecommendPanel만 수정합니다.
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useGroupsStore } from '../stores/groups'
import { errorMessage } from '../api/http'
import TrackSearch from '../components/music/TrackSearch.vue'
import RecommendPanel from '../components/recommend/RecommendPanel.vue'
const route=useRoute(), groups=useGroupsStore(), selected=ref([]), error=ref(''), message=ref(''), busy=ref(false)
const ready=computed(()=>{const members=groups.current?.members||[];return members.length>=2&&members.length<=6&&members.every(m=>m.tracks.length>=3)})
function select(track){if(selected.value.some(t=>t.id===track.id))return;if(selected.value.length>=5){error.value='최대 5곡까지 담을 수 있습니다.';return}selected.value.push(track)}
async function load(){error.value='';groups.current=null;selected.value=[];try{await groups.load(route.params.id)}catch(e){error.value=errorMessage(e)}}
async function save(){busy.value=true;error.value='';message.value='';try{await groups.saveSeeds(route.params.id,selected.value.map(t=>t.id));await groups.load(route.params.id);message.value='좋아하는 곡을 저장했습니다.'}catch(e){error.value=errorMessage(e)}finally{busy.value=false}}
onMounted(load);watch(()=>route.params.id,load)
</script>
<template><section><h1 class="h3">{{groups.current?.name||'그룹 방'}}</h1>
  <p v-if="error" class="alert alert-danger" role="alert">{{error}}</p><p v-if="message" role="status">{{message}}</p>
  <p v-if="groups.current">초대 코드: {{groups.current.invite_code}}</p>
  <ul><li v-for="member in groups.current?.members||[]" :key="member.user_id">{{member.nickname}} · {{member.tracks.length}}곡</li></ul>
  <TrackSearch @select="select" /><div class="card p-4 mt-3"><h2 class="h5">내가 고른 곡 (3~5개)</h2>
    <ul><li v-for="track in selected" :key="track.id">{{track.title}} <button class="btn btn-link btn-sm" @click="selected=selected.filter(t=>t.id!==track.id)">빼기</button></li></ul>
    <button class="btn btn-outline-primary" :disabled="busy||!groups.current||selected.length<3" @click="save">내 곡 저장</button>
  </div><RecommendPanel :group-id="route.params.id" :ready="ready" @generated="message='추천 결과가 저장되었습니다.'" />
</section></template>
