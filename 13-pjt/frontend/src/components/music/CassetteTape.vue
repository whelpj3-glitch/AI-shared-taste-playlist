<script setup>
// spinning이면 릴이 돌고, wound(0~1)만큼 테이프가 왼쪽에서 오른쪽으로 감깁니다.
import { computed } from 'vue'
const props = defineProps({ label: { type: String, default: '' }, spinning: Boolean, wound: { type: Number, default: 0.3 } })
// 감긴 넓이가 일정하게 옮겨 가도록 반지름은 제곱근으로 계산
const radius = share => Math.sqrt(13 ** 2 + share * (30 ** 2 - 13 ** 2))
const packs = computed(() => [radius(1 - props.wound), radius(props.wound)])
</script>
<template>
  <div class="cassette" :class="{ spinning }" aria-hidden="true">
    <svg viewBox="0 0 200 126">
      <defs><clipPath id="cassette-window"><rect x="42" y="54" width="116" height="34" rx="6" /></clipPath></defs>
      <rect x="1.5" y="1.5" width="197" height="123" rx="9" class="tape-body" />
      <circle v-for="p in [[9, 9], [191, 9], [9, 117], [191, 117]]" :key="p.join()" :cx="p[0]" :cy="p[1]" r="2.2" class="tape-screw" />
      <rect x="16" y="12" width="168" height="84" rx="5" class="tape-label" />
      <rect x="16" y="42" width="168" height="5" class="tape-stripe" />
      <rect x="42" y="54" width="116" height="34" rx="6" class="tape-window" />
      <g clip-path="url(#cassette-window)">
        <circle cx="68" cy="71" :r="packs[0]" class="tape-pack" /><circle cx="132" cy="71" :r="packs[1]" class="tape-pack" />
      </g>
      <g v-for="x in [68, 132]" :key="x" class="tape-reel">
        <circle :cx="x" cy="71" r="11" class="tape-hub" />
        <rect v-for="k in 6" :key="k" :x="x - 1.4" y="61.5" width="2.8" height="5" :transform="`rotate(${k * 60} ${x} 71)`" class="tape-tooth" />
      </g>
      <path d="M10.5 1.5h179a9 9 0 0 1 9 9V50C140 66 60 66 1.5 50V10.5a9 9 0 0 1 9-9z" class="tape-shine" />
      <path d="M46 124.5 53 103h94l7 21.5z" class="tape-foot" />
      <circle v-for="x in [66, 86, 114, 134]" :key="x" :cx="x" cy="114" r="3" class="tape-screw" />
    </svg>
    <span class="cassette-label">{{ label.replace(/ 플레이리스트$/, '') }}</span>
  </div>
</template>
