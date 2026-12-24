<script setup>
// 세로로 1씩 움직이는 조절 막대(0~100). 끌기는 직접 처리하고, 키보드와 화면 낭독기는 숨은 range 입력이 맡습니다.
import { computed, onBeforeUnmount, ref, watch } from 'vue'
const value = defineModel({ type: Number, required: true })
const props = defineProps({ inputId: { type: String, required: true }, describedby: { type: String, default: '' }, valueText: { type: String, default: '' }, top: { type: String, default: '' }, bottom: { type: String, default: '' }, disabled: Boolean })
const EDGE = 48  // 위아래 여백. CSS의 --edge와 같음
const track = ref(null), input = ref(null), dragging = ref(false)

// 보이는 위치가 실제 값을 부드럽게 따라감
const shown = ref(value.value)
let frame = 0, last = 0, grab = 0
function follow(now) {
  const step = 1 - Math.exp(-(now - last) / (dragging.value ? 45 : 110))
  last = now
  shown.value += (value.value - shown.value) * step
  if (Math.abs(value.value - shown.value) < .05) { shown.value = value.value; frame = 0 } else frame = requestAnimationFrame(follow)
}
watch(value, next => {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) shown.value = next
  else if (!frame) { last = performance.now(); frame = requestAnimationFrame(follow) }
})
onBeforeUnmount(() => cancelAnimationFrame(frame))

// 손잡이 근처 눈금은 밝아지고 옆으로 밀려남
const ticks = computed(() => Array.from({ length: 51 }, (_, n) => {
  const at = n * 2, near = Math.exp(-(((at - shown.value) / 11) ** 2))
  return { at, near, major: at % 10 === 0 }
}))
const numbers = computed(() => [0, 25, 50, 75, 100].map(at => ({ at, near: Math.exp(-(((at - shown.value) / 14) ** 2)) })))

const pointAt = event => {
  const box = track.value.getBoundingClientRect()
  return (1 - (event.clientY - box.top - EDGE) / (box.height - EDGE * 2)) * 100
}
const clamp = number => Math.min(100, Math.max(0, Math.round(number)))
function start(event) {
  if (props.disabled || event.button) return
  event.preventDefault()
  input.value.focus({ preventScroll: true, focusVisible: false })
  track.value.setPointerCapture(event.pointerId)
  dragging.value = true
  const point = pointAt(event)
  grab = Math.abs(point - value.value) < 12 ? value.value - point : 0  // 손잡이를 잡으면 튀지 않게
  value.value = clamp(point + grab)
}
const move = event => { if (dragging.value) value.value = clamp(pointAt(event) + grab) }
const stop = () => { dragging.value = false }
</script>
<template>
  <div class="dial" :class="{ 'is-dragging': dragging, 'is-disabled': disabled }" :style="{ '--v': shown / 100 }">
    <div ref="track" class="dial-track" @pointerdown="start" @pointermove="move" @pointerup="stop" @pointercancel="stop" @lostpointercapture="stop">
      <b v-for="n in numbers" :key="n.at" :style="{ '--at': n.at / 100, '--near': n.near }" aria-hidden="true">{{ n.at }}</b>
      <i v-for="t in ticks" :key="t.at" :class="{ major: t.major }" :style="{ '--at': t.at / 100, '--near': t.near }" />
      <span class="dial-line is-rest" /><span class="dial-line" />
      <svg class="dial-bump" viewBox="0 0 60 96" aria-hidden="true"><path d="M44 0C44 22 12 18 12 48S44 74 44 96" /></svg>
      <span class="dial-knob" aria-hidden="true"><svg viewBox="0 0 10 18"><path d="M5 1l4 5H1zM5 17l4-5H1z" /></svg></span>
      <input :id="inputId" ref="input" v-model.number="value" type="range" min="0" max="100" step="1" :disabled="disabled"
        aria-orientation="vertical" :aria-valuetext="`${value}, ${valueText}`" :aria-describedby="describedby">
    </div>
    <div class="dial-side" aria-hidden="true"><span>{{ top }}</span><strong>{{ Math.round(shown) }}</strong><span>{{ bottom }}</span></div>
  </div>
</template>
