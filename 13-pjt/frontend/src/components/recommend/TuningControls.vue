<script setup>
// 추천 조절값 두 가지(0~100). 상황 반영도는 1, 유사도는 25 단위. 50은 조절하지 않는 기본값입니다. 서버의 recommendations/tuning.py와 뜻이 같습니다.
import { computed, useId } from 'vue'
import Art from '../../design/Art.vue'
import SituationDial from './SituationDial.vue'
const tuning = defineModel({ type: Object, required: true })
// only를 주면 하나만 보여 줍니다: 'situation' 또는 'similarity'
const props = defineProps({ hasTracks: Boolean, hasText: { type: Boolean, default: true }, group: Boolean, disabled: Boolean, only: { type: String, default: '' } })
const id = useId()
const situation = computed(() => situationLevel(tuning.value.situation, props.group))
const similarity = computed(() => SIMILARITY[tuning.value.similarity / 25])
const near = computed(() => props.hasTracks ? tuning.value.similarity / 100 : .5)
const set = (key, event) => { tuning.value[key] = Number(event.target.value) }
</script>
<script>
const SITUATION = [
  { name: '분위기만 맞게', note: '제목은 상관없이 분위기가 어울리는 인기곡으로 골라요.' },
  { name: '편하게', note: '인기곡 위주에 상황과 이어지는 곡을 조금 섞어요.' },
  { name: '알아서 골고루', note: '상황을 읽고 어울리는 곡을 골고루 골라요.' },
  { name: '상황에 딱', note: '제목이나 가사가 상황과 이어지는 곡이 많아요.' },
  { name: '제목부터 센스 있게', note: '제목만 봐도 지금 상황이 떠오르는 곡을 찾아요.' },
]
// 그룹 추천은 AI가 아니라 수치로 고르므로 제목은 볼 수 없음
const GROUP_SITUATION = [
  { name: '인기곡 위주로', note: '분위기가 어울리는 곡 중 많이 듣는 노래를 먼저 골라요.' },
  { name: '조금 더 익숙하게', note: '인기곡을 평소보다 조금 더 담아요.' },
  { name: '알아서 골고루', note: '분위기와 인기를 고르게 살펴요.' },
  { name: '분위기에 맞게', note: '인기보다 분위기가 맞는지를 더 봐요.' },
  { name: '분위기에 딱', note: '덜 알려졌어도 분위기가 꼭 맞는 곡을 찾아요.' },
]
// 1씩 움직이지만 설명은 가장 가까운 단계(0·25·50·75·100)의 것. 서버가 AI에 보내는 지시문도 같은 기준
const situationLevel = (value, group) => (group ? GROUP_SITUATION : SITUATION)[Math.round(value / 25)]
export const SIMILARITY = [
  { name: '완전히 새롭게', note: '담은 곡과 장르도 가수도 다른 곡을 찾아요.' },
  { name: '조금 낯설게', note: '느낌만 살짝 통하는 새로운 곡이 많아요.' },
  { name: '고르게 섞기', note: '담은 곡의 취향을 고르게 반영해요.' },
  { name: '내 취향대로', note: '담은 곡과 분위기가 닮은 곡이 많아요.' },
  { name: '아주 비슷하게', note: '담은 곡과 가장 닮은 곡으로 골라요.' },
]
</script>
<template>
  <div class="tuning">
    <section v-if="only !== 'similarity'" class="fit">
      <label :for="`${id}-situation`">상황 반영도</label>
      <p :id="`${id}-situation-help`" class="tune-now"><strong>{{ situation.name }}</strong>{{ hasText ? situation.note : '상황을 문장으로 적으면 제목까지 살펴 골라요.' }}</p>
      <SituationDial v-model="tuning.situation" :input-id="`${id}-situation`" :describedby="`${id}-situation-help`" :value-text="situation.name"
        :top="group ? '분위기에 딱' : '제목까지 딱'" :bottom="group ? '인기곡' : '분위기만'" :disabled="disabled" />
    </section>
    <section v-if="only !== 'situation'" class="tune" :style="{ '--v': tuning.similarity / 100, '--near': near, '--heat': `color-mix(in oklab, #14c4b8, #ff7a1f ${tuning.similarity}%)` }">
      <div class="tune-art notes" :class="{ 'is-off': !hasTracks }" aria-hidden="true"><Art name="note-mine" /><Art name="note-found" /></div>
      <div class="tune-body">
        <label :for="`${id}-similarity`">담은 곡과의 유사도</label>
        <p :id="`${id}-help`" class="tune-now">
          <template v-if="hasTracks"><strong>{{ similarity.name }}</strong>{{ similarity.note }}</template>
          <template v-else><strong>담은 곡이 없어요</strong>좋아하는 곡을 담으면 조절할 수 있어요.</template>
        </p>
        <div class="glow-range" :class="{ 'is-off': !hasTracks }">
          <i v-for="n in 5" :key="n" :style="{ '--at': (n - 1) / 4 }" /><span class="glow-thumb" />
          <input :id="`${id}-similarity`" type="range" min="0" max="100" step="25" :value="tuning.similarity" :disabled="disabled || !hasTracks"
            :aria-valuetext="similarity.name" :aria-describedby="`${id}-help`" @input="set('similarity', $event)">
        </div>
        <div class="tune-ends" aria-hidden="true"><span>새로운 발견</span><span>아주 비슷하게</span></div>
      </div>
    </section>
  </div>
</template>
