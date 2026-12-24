<script setup>
// 구글 로그인 버튼. 서버에 GOOGLE_CLIENT_ID가 없으면 아무것도 보여 주지 않습니다.
import { onMounted, ref, useTemplateRef } from 'vue'
import { useAccountsStore } from '../../stores/accounts'
const emit = defineEmits(['credential'])
const accounts = useAccountsStore()
const box = useTemplateRef('box')
const clientId = ref('')
const failed = ref(false)

onMounted(async () => {
  try {
    clientId.value = await accounts.googleClientId()
    if (!clientId.value) return
    await loadGoogle()
    if (!box.value) return
    onCredential = credential => emit('credential', credential)
    if (started !== clientId.value) {
      window.google.accounts.id.initialize({ client_id: clientId.value, callback: response => onCredential(response.credential) })
      started = clientId.value
    }
    window.google.accounts.id.renderButton(box.value, {
      theme: 'outline', size: 'large', text: 'continue_with', shape: 'pill', locale: 'ko',
      width: Math.min(400, Math.floor(box.value.clientWidth)),
    })
  } catch { failed.value = true }
})
</script>
<script>
// 구글은 페이지마다 initialize를 한 번만 부르게 하므로 화면을 옮겨 다녀도 값을 유지합니다.
let started = '', loading, onCredential = () => {}
function loadGoogle() {
  if (window.google?.accounts?.id) return Promise.resolve()
  loading ??= new Promise((resolve, reject) => {
    const script = document.createElement('script')
    script.src = 'https://accounts.google.com/gsi/client?hl=ko'
    script.async = true
    script.onload = resolve
    script.onerror = () => { loading = undefined; script.remove(); reject(new Error('google')) }
    document.head.append(script)
  })
  return loading
}
</script>
<template>
  <div v-if="clientId" class="mt-4">
    <p class="text-center text-secondary small mb-2">또는</p>
    <p v-if="failed" class="text-center mb-0" role="status">구글 로그인을 불러오지 못했어요. 아이디로 로그인해 주세요.</p>
    <template v-else>
      <div ref="box" class="d-flex justify-content-center" style="min-height: 44px" />
      <p class="text-center text-secondary small mt-2 mb-0">처음이면 구글 계정의 이름을 닉네임으로 가입돼요.</p>
    </template>
  </div>
</template>
