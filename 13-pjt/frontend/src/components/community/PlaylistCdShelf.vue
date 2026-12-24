<script setup>
import { computed, nextTick, ref, useId } from 'vue'
import PlaylistCover from './PlaylistCover.vue'

const props = defineProps({
  items: { type: Array, required: true },
  selectedMood: { type: String, default: '' },
})
defineEmits(['select-mood'])

const shelfId = useId()
const selectedId = ref(null)
const selectedIndex = computed(() => props.items.findIndex(item => item.id === selectedId.value))
const selected = computed(() => props.items[selectedIndex.value])
const details = ref(null)
const coverColors = ['#9e5060', '#deb170', '#647cac', '#a59ab9', '#548478', '#e2d8a0', '#82638a', '#a1b7c9']
const cases = computed(() => {
  const center = props.items.flatMap((item, index) =>
    props.items.length <= 6 && index > 0 ? [null, item] : [item])
  const padding = Math.max(0, 21 - center.length)
  const front = Array(Math.floor(padding / 2)).fill(null)
  const back = Array(Math.ceil(padding / 2)).fill(null)
  return [...front, ...center, ...back]
})

async function selectDisc(id) {
  selectedId.value = selectedId.value === id ? null : id
  if (selectedId.value === null) return
  await nextTick()
  if (details.value?.getBoundingClientRect().bottom > window.innerHeight) {
    details.value.scrollIntoView({ block: 'nearest' })
  }
}

function browse(step) {
  const count = props.items.length
  if (!count) return
  const start = selectedIndex.value < 0 && step < 0 ? 0 : selectedIndex.value
  selectedId.value = props.items[(start + step + count) % count].id
}
</script>

<template>
  <div class="playlist-cd-shelf">
    <div class="playlist-cd-rack" :style="{ '--last-case': cases.length - 1 }"
      role="group" aria-label="플레이리스트 CD 진열대">
      <template v-for="(item, index) in cases" :key="item?.id ?? `sleeve-${index}`">
        <button v-if="item" type="button" class="playlist-cd-case"
          :style="{ '--case-index': index }" :aria-label="item.title" :title="item.title"
          :aria-expanded="selectedId === item.id" :aria-controls="shelfId"
          @click="selectDisc(item.id)" @keydown.esc="selectedId = null">
          <span class="playlist-cd-hit" aria-hidden="true"></span>
          <span class="playlist-cd-shell" aria-hidden="true">
            <span class="playlist-cd-cover">
              <PlaylistCover :title="item.title" :tags="item.mood_tags" :seed="item.id" />
            </span>
          </span>
        </button>
        <span v-else class="playlist-cd-case playlist-cd-sleeve" aria-hidden="true"
          :style="{ '--case-index': index, '--sleeve-color': coverColors[index % coverColors.length] }">
          <span class="playlist-cd-hit"></span>
          <span class="playlist-cd-shell"><span class="playlist-cd-sleeve-cover"></span></span>
        </span>
      </template>
    </div>
    <div class="playlist-cd-browse" role="group" aria-label="CD 넘기기">
      <button type="button" class="btn btn-sm btn-outline-secondary" @click="browse(-1)">이전 CD</button>
      <span class="playlist-meta" aria-live="polite">
        {{ selected ? `${selectedIndex + 1} / ${items.length}` : `${items.length}장` }}
      </span>
      <button type="button" class="btn btn-sm btn-outline-secondary" @click="browse(1)">다음 CD</button>
    </div>
    <section :id="shelfId" ref="details" :hidden="!selected">
      <div v-if="selected" class="playlist-cd-details">
        <div>
          <h2 class="h5 mb-2">{{ selected.title }}</h2>
          <div class="d-flex flex-wrap align-items-center gap-2">
            <button v-for="tag in selected.mood_tags" :key="tag" type="button" class="btn btn-sm rounded-pill"
              :class="selectedMood === tag ? 'btn-primary' : 'btn-outline-secondary'"
              :aria-pressed="selectedMood === tag" @click="$emit('select-mood', tag)">{{ tag }}</button>
            <span class="playlist-meta">좋아요 {{ selected.like_count }}</span>
          </div>
        </div>
        <RouterLink class="btn btn-primary" :to="{ name: 'playlist', params: { id: selected.id } }">
          플레이리스트 열기
        </RouterLink>
      </div>
    </section>
  </div>
</template>

<style scoped>
.playlist-cd-shelf { container-type: inline-size; margin-block: .6rem 1.5rem; }
.playlist-cd-rack {
  --case-width: clamp(6rem, 29cqw, 13.75rem);
  --case-height: calc(var(--case-width) * .94);
  --pull: clamp(1.15rem, 7cqw, 3.3rem);
  --rack-gutter: clamp(.55rem, 2cqw, 1.45rem);
  --step: min(clamp(1rem, 4.3cqw, 2rem),
    calc((100cqw - var(--case-width) - var(--pull) - var(--rack-gutter) * 2) / max(1, var(--last-case))));
  --rise: calc(var(--step) * .55);
  position: relative;
  isolation: isolate;
  width: calc(var(--rack-gutter) * 2 + var(--case-width) + var(--step) * var(--last-case) + var(--pull));
  height: calc(var(--rack-gutter) * 2 + var(--case-height) + var(--rise) * var(--last-case) + var(--pull));
  margin-inline: auto;
}
.playlist-cd-case {
  position: absolute;
  left: calc(var(--rack-gutter) + var(--step) * var(--case-index));
  top: calc(var(--rack-gutter) + var(--rise) * (var(--last-case) - var(--case-index)));
  --case-layer: calc(var(--last-case) - var(--case-index) + 1);
  width: var(--case-width);
  height: var(--case-height);
  padding: 0;
  border: 0;
  background: none;
  outline: none;
  pointer-events: none;
}
/* The front surfaces move independently of the original pointer targets. */
.playlist-cd-hit, .playlist-cd-shell {
  position: absolute;
  inset: 0;
  transform: skewY(11deg);
  transform-origin: 0 0;
}
.playlist-cd-hit {
  z-index: calc(120 + var(--case-layer));
  pointer-events: auto;
}
.playlist-cd-sleeve .playlist-cd-hit { pointer-events: none; }
.playlist-cd-shell {
  z-index: var(--case-layer);
  display: block;
  padding: .22rem .23rem .22rem clamp(.42rem, 1.3cqw, .78rem);
  border: 1px solid #ebebf0;
  border-right-color: #f8f8ff;
  border-radius: .23rem;
  background: linear-gradient(90deg, #f2f2fa 0 2px, #101115 3px, #333640 5%, #b2b6c3 6%, #f7f7fb 7%, #d7d9e5 9%, #eef0f6);
  box-shadow: inset 0 1px #fff, inset -1px 0 #fff, .15rem .15rem 0 #9396a0, .28rem .28rem 0 #4c505a, .6rem .7rem .8rem #15141c43;
  transition: transform .38s cubic-bezier(.22, 1, .36, 1), box-shadow .25s;
}
.playlist-cd-shell::after {
  content: '';
  pointer-events: none;
  position: absolute;
  inset: 1px 2px;
  border-radius: inherit;
  background: linear-gradient(130deg, #fff5, transparent 26%, transparent 80%, #e0eaff52);
}
.playlist-cd-case[aria-expanded='true'] .playlist-cd-shell {
  z-index: 100;
  transform: translate(var(--pull), calc(var(--pull) * .68)) skewY(7deg);
  box-shadow: inset 0 1px #fff, .19rem .18rem 0 #858996, .31rem .3rem 0 #414652, 1rem 1.25rem 1.4rem #15141c60;
}
.playlist-cd-case:focus-visible .playlist-cd-shell {
  z-index: 101;
  outline: 2px solid var(--accent);
  outline-offset: .25rem;
}
@media (hover: hover) and (pointer: fine) {
  .playlist-cd-sleeve .playlist-cd-hit { pointer-events: auto; }
  .playlist-cd-case:hover .playlist-cd-shell {
    z-index: 102;
    transform: translate(var(--pull), calc(var(--pull) * .68)) skewY(7deg);
    border-color: #fff;
    box-shadow: inset 0 1px #fff, .19rem .18rem 0 #858996, .31rem .3rem 0 #414652, 1rem 1.25rem 1.4rem #15141c60;
  }
}
.playlist-cd-sleeve-cover {
  display: block;
  height: 100%;
  background: linear-gradient(0deg, #1b213baf, transparent 51%),
    repeating-linear-gradient(113deg, #faf6ff25 0 2px, transparent 2px 8px), var(--sleeve-color);
}
.playlist-cd-sleeve:nth-child(3n) .playlist-cd-sleeve-cover {
  background: radial-gradient(ellipse at 70% 75%, #f5ddaf 0 27%, transparent 28%),
    linear-gradient(150deg, var(--sleeve-color) 0 45%, #333246 46%);
}
.playlist-cd-sleeve:nth-child(3n + 1) .playlist-cd-sleeve-cover {
  background: linear-gradient(15deg, var(--sleeve-color) 0 49%, #211f2c 50% 63%, #efdbad 64%);
}
.playlist-cd-browse {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: .75rem;
  padding-block: .5rem 1rem;
}
.playlist-cd-cover { display: block; height: 100%; overflow: hidden; background: #202029; }
.playlist-cd-cover :deep(:is(.playlist-cover, .taste-mark)) { display: block; width: 100%; height: 100%; object-fit: cover; }
.playlist-cd-cover :deep(.playlist-cover-ad) { object-fit: contain; }
.playlist-cd-cover :deep(.playlist-cover-press-photo) { object-view-box: inset(9% 14% 14.5%); }
.playlist-cd-details {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: .9rem 0 .2rem;
  border-top: 1px solid var(--line);
}
@media (prefers-reduced-motion: reduce) {
  .playlist-cd-shell { transition: none; }
}
</style>
