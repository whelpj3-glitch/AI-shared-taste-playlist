<script setup>
// 정진혁 소유. 부모(GroupRoomView)는 양우진 소유. props/emits 계약을 유지하세요.
import { computed, nextTick, onMounted, ref, useId } from 'vue'
import { useRecommendStore } from '../../stores/recommend'
import { errorMessage } from '../../api/http'
import TrackCard from '../music/TrackCard.vue'
import CassetteTape from '../music/CassetteTape.vue'
import PlayAll from '../music/PlayAll.vue'
import MoodFields from './MoodFields.vue'
import TuningControls, { SIMILARITY } from './TuningControls.vue'
import Mascot from '../../design/Mascot.vue'
const props = defineProps({
  groupId: { type: [String, Number], default: null },
  trackIds: { type: Array, default: null },
  soloPeople: { type: Array, default: null },
  localPeople: { type: Array, default: null },
  readinessMessage: { type: String, default: '' },
  ready: { type: Boolean, default: false },
})
const emit = defineEmits(['generated'])
const store = useRecommendStore()
const mood = defineModel('mood', { type: Object, default: () => ({ mood_text: '', tags: [] }) })
const busy = ref(false), error = ref('')
const DIRECTIONS = [['lively', '더 신나게'], ['calm', '더 잔잔하게'], ['cheer', '응원해 줘'], ['funny', '웃기게']]
const direction = ref('')
const tuning = ref({ situation: 50, similarity: 50 })
const used = ref([])  // 지금 보이는 결과에 쓴 조절값 이름
const output = ref(null)
// 75·100단계는 서버가 AI에 더 오래 생각하게 함 (tuning.py의 effort)
const waitText = computed(() => Math.round(tuning.value.situation / 25) <= 2
  ? '상황을 읽고 어울리는 곡을 찾고 있어요. 보통 10~20초, 길면 30초쯤 걸립니다.'
  : '제목까지 어울리는 곡을 꼼꼼히 찾고 있어요. 보통 20~40초, 길면 1분쯤 걸립니다.')
const formId = useId()
const hasTracks = computed(() => props.soloPeople ? props.soloPeople.some(person => person.track_ids.length)
  : props.trackIds ? props.trackIds.length > 0 : true)
const hasText = computed(() => !solo.value || Boolean(mood.value.mood_text.trim()))
const solo = computed(() => props.trackIds !== null || props.soloPeople !== null)
const localResult = ref(null)
const result = computed(() => solo.value || props.localPeople ? localResult.value : store.result)
const canGenerate = computed(() => props.ready && (props.localPeople
  ? props.localPeople.some(person => person.mood_text.trim() || person.tags.length)
  : mood.value.mood_text.trim() || mood.value.tags.length))
const nicknames = computed(() => new Map(result.value?.member_ratio.map(member => [member.user_id, member.nickname])))
const names = ids => ids.map(id => nicknames.value.get(id) || id).join(', ')

const tapeLabel = computed(() => (props.localPeople ?? [mood.value])
  .map(person => person.mood_text.trim() || person.tags.join(' · ')).filter(Boolean).join(' / '))
const queue = computed(() => result.value?.tracks.map(item => item.track))

onMounted(() => {
  if (!solo.value && !props.localPeople) store.result = null
})
// 기다리는 그림과 결과가 화면 아래에 생기므로 보이는 곳으로 옮김
async function showOutput() {
  await nextTick()
  output.value?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' })
}
async function generate(next = '') {
  if (busy.value || !canGenerate.value) return
  direction.value = next
  busy.value = true
  error.value = ''
  const { situation, similarity } = tuning.value
  used.value = [
    situation !== 50 && `상황 반영도 ${situation}`,
    similarity !== 50 && hasTracks.value && SIMILARITY[similarity / 25].name,
  ].filter(Boolean)
  showOutput()
  try {
    if (solo.value || props.localPeople) {
      localResult.value = null
      localResult.value = props.localPeople
        ? await store.localGroup(props.groupId, props.localPeople, tuning.value)
        : await store.solo({
          ...mood.value,
          ...tuning.value,
          direction: next,
          ...(props.soloPeople ? { people: props.soloPeople } : { track_ids: props.trackIds }),
        })
      emit('generated', localResult.value)
    } else {
      emit('generated', await store.generate(props.groupId, { ...mood.value, ...tuning.value }))
    }
  } catch (e) {
    const people = e.response?.data?.people
    error.value = Array.isArray(people) && people.some(item => typeof item === 'object')
      ? people.flatMap((fields, index) => Object.values(fields).flat().map(text => `${index + 1}번째 사람 · ${text}`)).join(' / ')
      : errorMessage(e)
  } finally {
    busy.value = false
    showOutput()
  }
}
</script>
<template>
  <div class="recommend">
    <section class="card p-4 recommend-form">
      <h2 class="h5">{{ localPeople ? '그룹 추천' : solo ? '듣고 싶은 분위기' : '함께할 분위기' }}</h2>
      <form :id="formId" @submit.prevent="generate()">
        <div class="recommend-grid">
          <div v-if="!localPeople">
            <MoodFields v-model="mood" :placeholder="solo ? '예: 우울해서 빵 먹고 싶어' : undefined" />
          </div>
          <TuningControls v-model="tuning" :only="$slots.default ? 'situation' : ''" :has-tracks="hasTracks" :has-text="hasText" :group="!solo" :disabled="busy" />
        </div>
      </form>
    </section>
    <!-- 곡을 고르는 화면이 들어오면 유사도는 그 옆에 둠 -->
    <div v-if="$slots.default" class="recommend-side stack">
      <slot />
      <section class="card p-4"><TuningControls v-model="tuning" only="similarity" :has-tracks="hasTracks" :disabled="busy" /></section>
    </div>
    <div class="recommend-go">
      <p v-if="!ready">{{ readinessMessage || (solo ? '좋아하는 곡을 3곡 이상 담아 주세요.' : '2~6명 모두 한 곡 이상 담으면 추천을 요청할 수 있습니다.') }}</p>
      <p v-else-if="localPeople && !canGenerate">한 사람 이상 분위기를 입력해 주세요.</p>
      <p v-else-if="soloPeople && !canGenerate">함께 들을 분위기 문장이나 태그를 입력해 주세요.</p>
      <button class="btn btn-primary btn-lg" :form="formId" :disabled="busy || !canGenerate">{{ busy ? '추천하는 중…' : '플레이리스트 생성' }}</button>
    </div>
    <section v-if="busy || error || result" ref="output" class="card p-4 recommend-result">
      <div v-if="busy" class="recording">
        <Mascot />
        <div class="recording-text">
          <CassetteTape :label="tapeLabel" spinning />
          <p role="status" class="mb-0"><strong>취향을 테이프에 담는 중이에요</strong>{{ solo && mood.mood_text.trim() ? waitText : '20곡을 고르고 이유를 쓰고 있어요. 10~20초 걸립니다.' }}</p>
        </div>
      </div>
      <p v-if="error" class="alert alert-danger mb-0" role="alert">{{ error }}</p>
      <div v-if="result && !busy" class="result" :class="{ 'mt-4': error }">
        <div class="result-side">
          <PlayAll :tracks="queue" :label="result.title" />
          <div>
            <h3 class="h4">{{ result.title }}</h3>
            <p v-if="result.understood" class="mb-2"><strong>이렇게 이해했어요</strong> · {{ result.understood }}</p>
            <p class="mb-1">분위기: {{ result.mood_tags.join(', ') }} · {{ result.tracks.length }}곡</p>
            <p v-if="used.length" class="mb-1">조절: {{ used.join(' · ') }}</p>
            <div v-if="solo && mood.mood_text.trim()" class="d-flex flex-wrap align-items-center gap-2 my-3" role="group" aria-label="다른 방향으로 다시 추천">
              <span class="small w-100">원하던 느낌이 아니라면</span>
              <button v-for="[key, name] in DIRECTIONS" :key="key" type="button" class="btn btn-sm"
                :class="direction === key ? 'btn-primary' : 'btn-outline-primary'" :aria-pressed="direction === key"
                :disabled="busy || !canGenerate" @click="generate(key)">{{ name }}</button>
            </div>
            <template v-if="!solo">
              <h4 class="h6 mt-3">멤버별 반영 비율</h4>
              <ul class="share-bars"><li v-for="member in result.member_ratio" :key="member.user_id" :style="{ '--v': member.ratio * 100 }"><span>{{ member.nickname }}</span><b>{{ Math.round(member.ratio * 100) }}%</b></li></ul>
            </template>
            <p v-if="solo && mood.mood_text.trim() && !result.understood" class="small text-secondary">상황에 꼭 맞는 곡을 충분히 찾지 못해 분위기가 비슷한 곡으로 골랐어요.</p>
            <p v-else-if="result.fallback" class="small text-secondary">AI 설명 대신 기본 설명을 보여드리고 있어요.</p>
            <RouterLink class="btn btn-outline-primary mt-2" :to="`/playlists/${result.playlist_id}`">저장된 플레이리스트 보기</RouterLink>
          </div>
        </div>
        <div class="result-tracks">
          <TrackCard v-for="item in result.tracks" :key="item.track.id" :track="item.track" :queue="queue" :queue-label="result.title">
            <span v-if="item.taste_names?.length" class="taste">{{ item.taste_names.join(', ') }} 취향</span>
            <span v-if="!solo" class="taste">{{ names(item.contributors) }} 취향</span>{{ item.reason }}
          </TrackCard>
        </div>
      </div>
    </section>
  </div>
</template>
