<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAccountsStore } from '../stores/accounts'
import { useGroupsStore } from '../stores/groups'
import { errorMessage } from '../api/http'
const accounts=useAccountsStore(), groups=useGroupsStore(), router=useRouter()
const name=ref(''), code=ref(''), error=ref(''), busy=ref(false)
async function enter(join) {
  if(!accounts.key) return router.push({name:'login',query:{redirect:'/'}})
  busy.value=true;error.value=''
  try { const data=await (join?groups.join(code.value):groups.create(name.value)); router.push(`/groups/${data.group_id ?? data.id}`) }
  catch(e){error.value=errorMessage(e)}finally{busy.value=false}
}
</script>
<template><section><h1>함께 들을 음악, 모두의 취향으로</h1><p>2~6명이 좋아하는 곡을 담고, 함께할 상황을 입력해보세요.</p>
  <p v-if="error" class="alert alert-danger" role="alert">{{error}}</p>
  <div class="row g-3"><form class="col-md-6" @submit.prevent="enter(false)"><div class="card p-4"><h2 class="h5">그룹 만들기</h2><label class="form-label" for="group-name">그룹 이름</label><input id="group-name" v-model="name" class="form-control mb-3" maxlength="100" required><button class="btn btn-primary" :disabled="busy">만들기</button></div></form>
  <form class="col-md-6" @submit.prevent="enter(true)"><div class="card p-4"><h2 class="h5">초대 코드로 참여</h2><label class="form-label" for="invite-code">초대 코드</label><input id="invite-code" v-model="code" class="form-control mb-3" maxlength="32" required><button class="btn btn-outline-primary" :disabled="busy">참여하기</button></div></form></div>
  <RouterLink class="d-inline-block mt-4" to="/playlists">다른 그룹의 플레이리스트 둘러보기 →</RouterLink>
</section></template>
