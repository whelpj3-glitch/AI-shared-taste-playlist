<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAccountsStore } from '../stores/accounts'
import { useGroupsStore } from '../stores/groups'
import { errorMessage } from '../api/http'
import Art from '../design/Art.vue'
import ListeningScene from '../design/ListeningScene.vue'
const accounts = useAccountsStore()
const groups = useGroupsStore()
const DISCS = [
  { id: 'recommend', title: '노래 추천받기', art: 'solo', destination: 'solo' },
  { id: 'create', title: '그룹 만들기', art: 'group' },
  { id: 'join', title: '초대 코드로 참여', art: 'invite' },
  { id: 'share', title: '공유 플레이리스트', art: 'share', destination: 'playlists' },
]
const selected = ref('')
const disc = computed(() => DISCS.find(item => item.id === selected.value))
const opening = ref(false)
const rack = ref(null)
const activeIndex = computed(() => DISCS.findIndex(item => item.id === selected.value))
const route = useRoute()
const router = useRouter()
const name = ref('')
const code = ref('')
const error = ref('')
const busy = ref(false)
const groupNameInput = ref(null)
const inviteCodeInput = ref(null)
let mounted = true

// 바깥을 누르면 꺼낸 CD를 도로 넣는다. 입력 칸에서 글자를 끌다가 바깥에서 놓은 경우와 재생 바 같은 다른 버튼은 제외
let pressedOutside = false
const isOutside = target => !target.closest('.cd-case, .cd-panel, a, button, input, iframe')
const onPress = event => { pressedOutside = isOutside(event.target) }
const onClick = event => {
  if (selected.value && pressedOutside && isOutside(event.target)) selectDisc('')
}
onMounted(() => {
  document.addEventListener('pointerdown', onPress)
  document.addEventListener('click', onClick)
})
onBeforeUnmount(() => {
  mounted = false
  document.removeEventListener('pointerdown', onPress)
  document.removeEventListener('click', onClick)
})

watch(() => route.query.invite, async (invite) => {
  if (typeof invite !== 'string' || !invite.trim() || invite.length > 32) return
  selected.value = 'join'
  opening.value = false
  code.value = invite.trim()
  error.value = ''
  await nextTick()
  inviteCodeInput.value?.focus()
}, { immediate: true })

async function selectDisc(id) {
  const previous = selected.value
  if (opening.value && id) return
  selected.value = previous === id ? '' : id
  error.value = ''
  if (!selected.value) {
    opening.value = false
    await nextTick()
    rack.value?.querySelector(`[data-disc="${previous}"]`)?.focus()
    return
  }

  const { destination } = disc.value
  opening.value = Boolean(destination)
  await nextTick()
  const button = rack.value?.querySelector(`[data-disc="${id}"]`)
  if (button) await Promise.allSettled(button.getAnimations().map(animation => animation.finished))
  if (!mounted || selected.value !== id) return

  if (destination) {
    try {
      const failure = await router.push({ name: destination })
      if (failure && mounted) await selectDisc('')
    } catch (e) {
      if (mounted) {
        await selectDisc('')
        error.value = errorMessage(e)
      }
    }
    return
  }
  const input = id === 'create' ? groupNameInput.value : inviteCodeInput.value
  input?.focus()
}

async function enter(join) {
  if (busy.value) return
  const invite = code.value
  if (!accounts.key) {
    const redirect = router.resolve({
      name: 'home',
      query: join ? { invite } : {},
    }).fullPath
    await router.push({ name: 'login', query: { redirect } })
    return
  }

  busy.value = true
  error.value = ''
  try {
    const id = join
      ? (await groups.join(invite)).group_id
      : (await groups.create(name.value)).id
    await router.push({ name: 'group', params: { id } })
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="cd-home">
    <header class="cd-heading">
      <h1>오늘은 무슨 음악?</h1>
    </header>

    <div class="cd-console">
      <div ref="rack" class="cd-rack" :class="{ 'is-open': disc }" :style="{ '--active-index': activeIndex }"
        role="group" aria-label="홈 기능 CD 선택" :aria-busy="opening" @keydown.esc="selectDisc('')">
        <button v-for="(item, index) in DISCS" :key="item.id" type="button" class="cd-case"
          :class="{ 'is-selected': selected === item.id }" :style="{ '--case-index': index }" :data-disc="item.id"
          :aria-expanded="item.destination ? undefined : selected === item.id"
          :aria-controls="item.destination ? undefined : 'home-disc-panel'"
          :aria-disabled="opening || undefined" @click="selectDisc(item.id)">
          <span class="cd-case-cover" aria-hidden="true">
            <Art :name="item.art" />
          </span>
          <span class="cd-case-title">{{ item.title }}</span>
        </button>
      </div>

      <p v-if="error && !disc" class="alert alert-danger" role="alert">{{ error }}</p>
      <section id="home-disc-panel" class="cd-panel" :hidden="!disc || opening"
        :aria-labelledby="disc && !opening ? 'home-disc-title' : undefined" @keydown.esc="selectDisc('')">
        <div class="cd-panel-heading">
          <h2 id="home-disc-title">{{ disc?.title }}</h2>
          <button type="button" class="btn btn-sm btn-outline-secondary cd-return" @click="selectDisc('')">CD 넣기</button>
        </div>
        <p v-if="error" class="alert alert-danger" role="alert">{{ error }}</p>
        <form v-if="selected === 'create'" class="cd-form" @submit.prevent="enter(false)">
          <label for="group-name">그룹 이름</label>
          <input id="group-name" ref="groupNameInput" v-model.trim="name" class="form-control" maxlength="100" required>
          <button class="btn btn-primary" :disabled="busy">만들기</button>
        </form>
        <form v-else-if="selected === 'join'" class="cd-form" @submit.prevent="enter(true)">
          <label for="invite-code">초대 코드</label>
          <input id="invite-code" ref="inviteCodeInput" v-model.trim="code" class="form-control" maxlength="32"
            autocapitalize="off" spellcheck="false" placeholder="친구에게 받은 초대 코드" required>
          <button class="btn btn-primary" :disabled="busy || !code">참여하기</button>
        </form>
      </section>
      <ListeningScene />
    </div>
  </section>
</template>

<style src="../design/home-cds.css"></style>
