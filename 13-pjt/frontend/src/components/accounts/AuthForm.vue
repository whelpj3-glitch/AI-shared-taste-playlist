<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAccountsStore } from '../../stores/accounts'
import { errorMessage } from '../../api/http'
import GoogleButton from './GoogleButton.vue'
import Mascot from '../../design/Mascot.vue'
const props = defineProps({ signup: Boolean })
const store=useAccountsStore(), route=useRoute(), router=useRouter()
const username=ref(''), nickname=ref(''), password=ref(''), password2=ref(''), error=ref(''), busy=ref(false)
const redirect = computed(() => {
  const target = route.query.redirect
  if (typeof target === 'string' && target.startsWith('/') && !target.startsWith('//') && !target.includes('\\')) return target
  return undefined
})
async function submit() {
  busy.value=true; error.value=''
  try {
    if(props.signup) await store.signup({username:username.value,nickname:nickname.value,password1:password.value,password2:password2.value})
    else await store.login({username:username.value,password:password.value})
    await router.push(redirect.value ?? (props.signup ? '/me' : '/'))
  } catch(e) { error.value=errorMessage(e) } finally { busy.value=false }
}
async function google(credential) {
  if (busy.value) return
  busy.value=true; error.value=''
  try {
    const created = await store.google(credential)
    await router.push(redirect.value ?? (created ? '/me' : '/'))
  } catch(e) { error.value=errorMessage(e) } finally { busy.value=false }
}
</script>
<template><div class="auth"><div class="auth-side"><Mascot /><p>취향이 겹치는 곳에서<br>함께 들을 노래를 찾아요</p></div><form class="card p-4" @submit.prevent="submit">
  <h1 class="h3">{{ signup ? '회원가입' : '로그인' }}</h1>
  <label for="username" class="form-label">아이디</label><input id="username" v-model="username" class="form-control mb-3" autocomplete="username" maxlength="150" required>
  <template v-if="signup"><label for="nickname" class="form-label">닉네임</label><input id="nickname" v-model="nickname" class="form-control mb-3" maxlength="30"></template>
  <label for="password" class="form-label">비밀번호</label><input id="password" v-model="password" class="form-control mb-3" type="password" :autocomplete="signup ? 'new-password':'current-password'" required>
  <template v-if="signup"><label for="password2" class="form-label">비밀번호 확인</label><input id="password2" v-model="password2" class="form-control mb-3" type="password" autocomplete="new-password" required></template>
  <p v-if="error" class="alert alert-danger" role="alert">{{ error }}</p><button class="btn btn-primary" :disabled="busy">{{ busy ? '처리 중…' : signup ? (redirect ? '가입하고 계속하기' : '가입 후 취향 설정') : '로그인' }}</button>
  <GoogleButton @credential="google" />
  <p class="mt-3 mb-0">{{signup?'이미 계정이 있나요?':'처음 오셨나요?'}} <RouterLink :to="{ name: signup ? 'login' : 'signup', query: { redirect } }">{{signup?'로그인':'회원가입'}}</RouterLink></p>
</form></div></template>
