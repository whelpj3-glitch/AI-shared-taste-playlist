<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAccountsStore } from '../../stores/accounts'
import { errorMessage } from '../../api/http'
const props = defineProps({ signup: Boolean })
const store=useAccountsStore(), route=useRoute(), router=useRouter()
const username=ref(''), nickname=ref(''), password=ref(''), password2=ref(''), error=ref(''), busy=ref(false)
async function submit() {
  busy.value=true; error.value=''
  try {
    if(props.signup) await store.signup({username:username.value,nickname:nickname.value,password1:password.value,password2:password2.value})
    else await store.login({username:username.value,password:password.value})
    const target=route.query.redirect
    router.push(props.signup ? '/me' : typeof target==='string' && target.startsWith('/') && !target.startsWith('//') ? target : '/')
  } catch(e) { error.value=errorMessage(e) } finally { busy.value=false }
}
</script>
<template><form class="card p-4" @submit.prevent="submit">
  <h1 class="h3">{{ signup ? '회원가입' : '로그인' }}</h1>
  <label for="username" class="form-label">아이디</label><input id="username" v-model="username" class="form-control mb-3" autocomplete="username" maxlength="150" required>
  <template v-if="signup"><label for="nickname" class="form-label">닉네임</label><input id="nickname" v-model="nickname" class="form-control mb-3" maxlength="30"></template>
  <label for="password" class="form-label">비밀번호</label><input id="password" v-model="password" class="form-control mb-3" type="password" :autocomplete="signup ? 'new-password':'current-password'" required>
  <template v-if="signup"><label for="password2" class="form-label">비밀번호 확인</label><input id="password2" v-model="password2" class="form-control mb-3" type="password" autocomplete="new-password" required></template>
  <p v-if="error" class="alert alert-danger" role="alert">{{ error }}</p><button class="btn btn-primary" :disabled="busy">{{busy?'처리 중…':signup?'가입 후 취향 설정':'로그인'}}</button>
  <RouterLink class="mt-3" :to="signup?'/login':'/signup'">{{signup?'로그인':'회원가입'}}</RouterLink>
</form></template>
