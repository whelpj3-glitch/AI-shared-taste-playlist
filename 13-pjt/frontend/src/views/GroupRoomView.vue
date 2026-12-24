<script setup>
// 양우진 소유. 정진혁은 TrackSearch/RecommendPanel만 수정합니다.
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useGroupsStore } from '../stores/groups'
import { useAccountsStore } from '../stores/accounts'
import { errorMessage } from '../api/http'
import TrackSearch from '../components/music/TrackSearch.vue'
import RecommendPanel from '../components/recommend/RecommendPanel.vue'
import GroupParticipantCard from '../components/recommend/GroupParticipantCard.vue'
import MoodFields from '../components/recommend/MoodFields.vue'
import Art from '../design/Art.vue'

const route = useRoute()
const router = useRouter()
const groups = useGroupsStore()
const accounts = useAccountsStore()
const room = ref(null)
const selected = ref([])
const error = ref('')
const message = ref('')
const loading = ref(true)
const busy = ref(false)
const refresh = ref(0)
const emptyMood = () => ({ mood_text: '', tags: [] })
const ownMood = ref(emptyMood())
const guests = ref([])
let nextGuestId = 0
const localPeople = computed(() => [
  { tracks: selected.value, mood: ownMood.value }, ...guests.value,
].map(({ tracks, mood }) => ({ track_ids: tracks.map(track => track.id), ...mood })))
const localReady = computed(() => localPeople.value.every(person => person.track_ids.length >= 1))
function addGuest() {
  if (guests.value.length < 5) guests.value.push({ id: nextGuestId++, tracks: [], mood: emptyMood() })
}
const groupId = computed(() => route.params.id)
const inviteInput = ref(null)
const inviteStatus = ref('')
const inviteLocation = computed(() => ({ name: 'home', query: { invite: room.value?.invite_code } }))
const isShareableHost = hostname => !/^(?:127(?:\.\d{1,3}){3}|(?:.+\.)?localhost\.?|0\.0\.0\.0|\[::1?\])$/i.test(hostname)
const windowOrigin = window.location.origin

function inviteOrigin() {
  if (import.meta.env.VITE_PUBLIC_SITE_URL) {
    try {
      const site = new URL(import.meta.env.VITE_PUBLIC_SITE_URL)
      if (['http:', 'https:'].includes(site.protocol) && !site.username && !site.password && isShareableHost(site.hostname)) {
        return site.origin
      }
    } catch {
      // Fall back to the address the browser used.
    }
  }
  return isShareableHost(window.location.hostname) ? windowOrigin : ''
}

const shareOrigin = inviteOrigin()
const inviteUrl = computed(() => shareOrigin ? new URL(router.resolve(inviteLocation.value).href, shareOrigin).href : '')

async function copyInvite() {
  const input = inviteInput.value
  try {
    await navigator.clipboard.writeText(inviteUrl.value)
    if (inviteInput.value === input) inviteStatus.value = '초대 링크를 복사했어요.'
  } catch {
    if (inviteInput.value !== input) return
    input.focus()
    input.select()
    inviteStatus.value = '선택된 초대 링크를 복사해 주세요.'
  }
}
const savedSeeds = computed(() => (
  room.value?.members.find(member => member.user_id === accounts.me?.id)?.tracks ?? []
))
const dirty = computed(() => selected.value.map(track => track.id).join(',') !== savedSeeds.value.map(track => track.id).join(','))
const ready = computed(() => {
  const members = room.value?.members ?? []
  return members.length >= 2 && members.length <= 6 && members.every(member => member.tracks.length >= 1)
})

watch([groupId, refresh], async ([id], [previousId], onCleanup) => {
  const request = new AbortController()
  onCleanup(() => request.abort())
  if (id !== previousId) {
    room.value = null
    selected.value = []
    ownMood.value = emptyMood()
    guests.value = []
    message.value = ''
    inviteStatus.value = ''
  }
  if (!id) return
  loading.value = true
  error.value = ''
  try {
    const detail = await groups.load(id, request.signal)
    if (!request.signal.aborted) {
      const initialize = !room.value || !dirty.value
      room.value = detail
      if (initialize) selected.value = [...savedSeeds.value]
    }
  } catch (e) {
    if (!request.signal.aborted) {
      room.value = null
      error.value = errorMessage(e)
    }
  } finally {
    if (!request.signal.aborted) loading.value = false
  }
}, { immediate: true })

function select(track) {
  if (busy.value) return
  if (selected.value.some(item => item.id === track.id)) return
  if (selected.value.length >= 5) {
    error.value = '최대 5곡까지 담을 수 있습니다.'
    return
  }
  selected.value.push(track)
}

async function save() {
  if (busy.value || !dirty.value || !selected.value.length) return
  const id = groupId.value
  busy.value = true
  error.value = ''
  message.value = ''
  try {
    const { tracks } = await groups.saveSeeds(id, selected.value.map(track => track.id))
    if (id === groupId.value && room.value) {
      const member = room.value.members.find(item => item.user_id === accounts.me?.id)
      if (member) member.tracks = tracks
      selected.value = [...tracks]
      refresh.value++
      message.value = '좋아하는 곡을 저장했습니다.'
    }
  } catch (e) {
    if (id === groupId.value) error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

async function removeGroup() {
  if (busy.value || loading.value || !room.value || room.value.owner_id !== accounts.me?.id) return
  if (!window.confirm(`“${room.value.name}” 그룹을 삭제할까요?\n삭제하면 되돌릴 수 없습니다. 멤버들은 그룹을 통해 보던 비공개 플레이리스트를 더 이상 볼 수 없습니다.`)) return

  const id = groupId.value
  busy.value = true
  error.value = ''
  try {
    await groups.remove(id)
    if (id === groupId.value) await router.push({ name: 'home' })
  } catch (e) {
    if (id === groupId.value) error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section>
    <div class="page-title mb-4"><Art name="group" floating /><h1 class="h3">{{ room?.name ?? '그룹 방' }}</h1></div>
    <p v-if="error" class="alert alert-danger" role="alert">{{ error }}</p>
    <p v-if="loading" role="status">그룹 정보를 불러오는 중입니다.</p>
    <p v-if="message" role="status">{{ message }}</p>

    <div v-if="room" class="room stack">
      <div class="card p-4 room-members">
        <div class="d-flex flex-wrap gap-2 justify-content-between align-items-center">
          <h2 class="h5 mb-0">그룹 멤버 ({{ room.members.length }}/6명)</h2>
          <div class="d-flex flex-wrap gap-2">
            <button type="button" class="btn btn-outline-secondary btn-sm" :disabled="loading || busy" @click="refresh++">
              멤버 새로고침
            </button>
            <button v-if="room.owner_id === accounts.me?.id" type="button" class="btn btn-outline-danger btn-sm" :disabled="loading || busy" @click="removeGroup">
              그룹 삭제
            </button>
          </div>
        </div>
        <p class="invite">초대 코드 <code>{{ room.invite_code }}</code></p>
        <div v-if="inviteUrl" class="mb-3">
          <label for="group-invite-link" class="form-label">초대 링크</label>
          <div class="input-group">
            <input id="group-invite-link" ref="inviteInput" class="form-control" :value="inviteUrl" readonly @focus="$event.target.select()">
            <button type="button" class="btn btn-outline-primary" @click="copyInvite">링크 복사</button>
          </div>
          <RouterLink v-if="shareOrigin === windowOrigin" class="d-inline-block mt-2" :to="inviteLocation">초대 링크 열기</RouterLink>
          <a v-else class="d-inline-block mt-2" :href="inviteUrl">초대 링크 열기</a>
          <p v-if="inviteStatus" class="small mt-2 mb-0" role="status">{{ inviteStatus }}</p>
        </div>
        <p v-else class="small text-secondary mb-3">지금 주소는 이 기기에서만 열려요. 팀원도 접속할 수 있는 네트워크 주소나 배포 주소에서 이 방을 열면 초대 링크가 나타나요.</p>
        <ul class="member-list">
          <li v-for="member in room.members" :key="member.user_id">
            {{ member.nickname }}<span v-if="member.user_id === room.owner_id"> (방장)</span>
            <span class="text-secondary"> · {{ member.tracks.length }}곡</span>
          </li>
        </ul>
        <p v-if="room.members.length === 1" class="text-secondary mt-3 mb-0">
          초대 코드나 링크를 친구에게 공유해 2명 이상 모여보세요.
        </p>
      </div>

      <div class="room-main stack">
        <div class="room-people stack">
          <section class="card p-4">
            <h2 class="h5 mb-3">첫 번째 사람 (나)</h2>
            <TrackSearch :key="room.id" :selected-ids="selected.map(track => track.id)" @select="select" />
            <section class="mt-3">
              <h3 class="h6">내가 담은 곡 ({{ selected.length }}/5)</h3>
              <ul v-if="selected.length" class="picked">
                <li v-for="track in selected" :key="track.id">
                  <span>{{ track.title }} · {{ track.artist }}</span>
                  <button type="button" class="btn btn-link btn-sm" :aria-label="`${track.title} 빼기`" :disabled="busy" @click="selected = selected.filter(item => item.id !== track.id)">빼기</button>
                </li>
              </ul>
              <p v-else class="text-secondary">한 곡만 담아도 돼요. 3곡 이상 담으면 취향을 더 잘 맞춰요.</p>
              <button class="btn btn-outline-primary" :disabled="busy || loading || !dirty || !selected.length" @click="save">내 곡 저장</button>
            </section>
            <section v-if="guests.length" class="mt-3">
              <h3 class="h6">듣고 싶은 분위기</h3>
              <MoodFields v-model="ownMood" />
            </section>
          </section>
          <GroupParticipantCard v-for="(guest, index) in guests" :key="guest.id" v-model="guests[index]" :number="index + 2" @remove="guests.splice(index, 1)" />
          <div v-if="guests.length < 5">
            <button type="button" class="btn btn-outline-primary add-person" aria-describedby="local-participant-help" @click="addGuest">+ 사람 추가</button>
            <p id="local-participant-help" class="small text-secondary mt-2 mb-0">초대하지 않고 이 화면에서 곡과 분위기를 함께 입력해요.</p>
          </div>
        </div>
        <RecommendPanel v-if="!guests.length" :key="room.id" v-model:mood="ownMood" :group-id="route.params.id"
          :ready="ready && !busy && !loading" @generated="message = '추천 결과가 저장되었습니다.'" />
        <RecommendPanel v-else :key="`local-${room.id}`" :group-id="route.params.id" :local-people="localPeople"
          :ready="localReady" @generated="message = '추천 결과가 저장되었습니다.'" />
      </div>
    </div>
    <RouterLink v-else-if="!loading" :to="{ name: 'home' }">홈으로 돌아가기</RouterLink>
  </section>
</template>
