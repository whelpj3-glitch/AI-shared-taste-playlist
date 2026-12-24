<script setup>
// 지금 보는 페이지의 색감과 레이아웃을 고르는 창. 고르는 동안 뒤 화면이 보이도록 화면을 가리지 않습니다.
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useDesignStore } from './store'
import { layoutFor, PAGES, STYLES, THEMES } from './options'

const props = defineProps({ page: { type: String, required: true } })
const design = useDesignStore()
const open = ref(false), said = ref('')
const panel = ref(null), opener = ref(null)
const theme = computed(() => design.theme)
const styles = computed(() => STYLES.map(style => ({ ...style, thumb: layoutFor(style, props.page).thumb })))

async function show() {
  open.value = true
  said.value = ''
  await nextTick()
  panel.value?.focus()
}
async function hide() {
  open.value = false
  await nextTick()
  opener.value?.focus()
}
function choose(choice) {
  design.set(choice)
  said.value = ''
}
function reset() {
  design.reset()
  said.value = '기본 디자인을 적용했습니다.'
}
const onKey = event => { if (event.key === 'Escape' && open.value) hide() }
onMounted(() => addEventListener('keydown', onKey))
onBeforeUnmount(() => removeEventListener('keydown', onKey))
</script>

<template>
  <button v-if="!open" ref="opener" type="button" class="design-open" aria-haspopup="dialog" @click="show">
    <span class="design-dots" aria-hidden="true"><i v-for="color in theme.colors" :key="color" :style="{ background: color }" /></span>
    디자인
  </button>
  <Transition name="design">
    <section v-if="open" ref="panel" class="design-panel" role="dialog" aria-labelledby="design-title" tabindex="-1">
      <header>
        <h2 id="design-title">전체 디자인</h2>
        <button type="button" class="btn btn-outline-secondary btn-sm" @click="hide">닫기</button>
      </header>
      <div class="design-body">
        <fieldset>
          <legend>{{ PAGES[page].name }} 레이아웃 미리보기</legend>
          <div class="design-layouts">
            <label v-for="item in styles" :key="item.id" class="design-option">
              <input type="radio" name="design-layout" class="visually-hidden" :checked="design.choice.style === item.id" @change="choose({ style: item.id })">
              <svg viewBox="0 0 48 32" aria-hidden="true">
                <rect v-for="(r, i) in item.thumb" :key="i" :x="r[0]" :y="r[1]" :width="r[2]" :height="r[3]" rx="1.5" :class="{ main: r[4] }" />
              </svg>
              <span>{{ item.name }}</span>
            </label>
          </div>
          <p class="design-narrow">화면이 좁으면 한 줄로 쌓여서 차이가 작게 보여요.</p>
        </fieldset>
        <fieldset>
          <legend>색감</legend>
          <div class="design-themes">
            <label v-for="item in THEMES" :key="item.id" class="design-option">
              <input type="radio" name="design-theme" class="visually-hidden" :checked="theme.id === item.id" @change="choose({ theme: item.id })">
              <span class="design-swatch" aria-hidden="true"><i v-for="color in item.colors" :key="color" :style="{ background: color }" /></span>
              <span>{{ item.name }}<small>{{ item.note }}</small></span>
            </label>
          </div>
        </fieldset>
      </div>
      <footer>
        <button type="button" class="btn btn-outline-secondary btn-sm" @click="reset">기본으로</button>
        <p role="status">{{ said }}</p>
      </footer>
    </section>
  </Transition>
</template>
