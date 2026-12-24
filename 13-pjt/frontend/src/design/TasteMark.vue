<script setup>
// 광택 있는 공 두 개 = 두 취향이 만나는 자리. seed마다 다른 모양의 표지가 됩니다.
import { computed, useId } from 'vue'
const props = defineProps({ seed: { type: Number, required: true } })
const id = useId()
const discs = computed(() => {
  const n = props.seed * 47
  return [
    { x: 62 + n % 36, y: 66 + n % 34, r: 40 + n % 19 },
    { x: 126 + n % 41, y: 84 + n % 31, r: 26 + n % 23 },
  ]
})
</script>
<template>
  <svg class="taste-mark" viewBox="10 0 200 180" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
    <defs>
      <radialGradient :id="`${id}-shine`" cx=".34" cy=".26" r=".8">
        <stop offset="0" stop-color="#fff" stop-opacity=".9" /><stop offset=".16" stop-color="#fff" stop-opacity=".35" />
        <stop offset=".45" stop-color="#fff" stop-opacity="0" /><stop offset=".8" stop-color="#000" stop-opacity=".22" /><stop offset="1" stop-color="var(--glow)" stop-opacity=".7" />
      </radialGradient>
      <radialGradient :id="`${id}-cast`"><stop offset=".3" stop-opacity=".34" /><stop offset="1" stop-opacity="0" /></radialGradient>
    </defs>
    <g v-for="(disc, i) in discs" :key="i" :class="`disc-${i + 1}`">
      <circle :cx="disc.x + 16" :cy="disc.y + 22" :r="disc.r * 1.15" :fill="`url(#${id}-cast)`" />
      <circle :cx="disc.x" :cy="disc.y" :r="disc.r" class="disc-body" />
      <circle :cx="disc.x" :cy="disc.y" :r="disc.r" :fill="`url(#${id}-shine)`" />
    </g>
  </svg>
</template>
