<script setup>
import { ref } from 'vue'
import { useAccountsStore } from '../stores/accounts'
import { errorMessage } from '../api/http'
const accounts=useAccountsStore(), genres=ref(accounts.me?.favorite_genres.join(', ')||''),error=ref(''),message=ref(''),busy=ref(false)
async function save(){busy.value=true;error.value='';message.value='';try{await accounts.saveGenres(genres.value.split(',').map(s=>s.trim()).filter(Boolean));message.value='취향을 저장했습니다.'}catch(e){error.value=errorMessage(e)}finally{busy.value=false}}
</script>
<template><section><h1 class="h3">{{accounts.me?.nickname||accounts.me?.username}}님의 마이페이지</h1>
  <form class="card p-4" @submit.prevent="save"><h2 class="h5">내 장르</h2><label for="genres" class="form-label">선호 장르 1~3개 (쉼표로 구분)</label><input id="genres" v-model="genres" class="form-control mb-3" placeholder="R&B, 록" required><p v-if="error" class="alert alert-danger" role="alert">{{error}}</p><p v-if="message" role="status">{{message}}</p><button class="btn btn-primary" :disabled="busy">설문 저장</button></form>
  <section class="card p-4 mt-3"><h2 class="h5">내 그룹 · 저장 목록</h2><p>F13 구현 예정: 본인 그룹·저장 플레이리스트 탭과 조회 API를 추가합니다.</p></section>
</section></template>
