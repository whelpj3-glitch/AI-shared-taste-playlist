<script setup>
import { computed } from 'vue'
import TasteMark from '../../design/TasteMark.vue'

const props = defineProps({
  title: { type: String, required: true },
  tags: { type: Array, required: true },
  seed: { type: Number, required: true },
})

const manUnited = /맨유|맨체스터\s*유나이티드|\b(?:man\s*utd|manchester\s*united)\b/u
const score = /(?<!\d)3\s*(?:대|[:：-])\s*2(?!\d)|삼\s*대\s*이/u
const titleScenes = [
  ['we-love-3min', /(?:위\s*럽|\bwe\s*love)\s*(?:제\s*)?3\s*(?:부|분)/u],
  ['man-united-curry', /3\s*분\s*(?:요리|카레)/u],
  ['man-united-curry-tasting', /(?:카레|커리|짜장).{0,12}(?:시식|먹|한\s*입)|(?:시식|먹).{0,12}(?:카레|커리|짜장)/u],
  ['man-united-rooney', /루니|\brooney\b/u],
  ['strength-training', /(?:멘탈|마음|정신력).{0,18}(?:근육|단련)|근육.{0,12}단련|역도|근력\s*운동|웨이트\s*트레이닝/u],
  ['night-walk', /(?:밤|새벽|야간).{0,15}(?:산책|걷|거리)|(?:산책|걷).{0,15}(?:밤|새벽)|\b(?:night walk|midnight walk)\b/u],
  ['quiet-afternoon', /(?:조용|차분|한적|느긋|여유).{0,15}오후|오후.{0,15}(?:조용|차분|한적|느긋|여유)|\bquiet afternoon\b/u],
  ['drive', /(?:퇴근|출근).{0,12}(?:드라이브|운전)/u],
  ['night-yawn', /하품|졸음|졸리|피곤/u],
]

const moodJokes = [
  ['football', /축구|응원|맨유|아스날|경기장|월드컵|\b(?:football|soccer|arsenal)\b/u],
  ['drive', /드라이브|운전|도로|퇴근길|\b(?:drive|driving|highway)\b/u],
  ['workout', /운동|근육|헬스|러닝|달리기|러닝머신|\b(?:workout|gym|running)\b/u],
  ['party', /파티|페스티벌|축제|댄스|\b(?:party|dance|festival)\b/u],
  ['nature', /라마|알파카|목장|동물원|\b(?:llama|alpaca|zoo)\b/u],
  ['night', /밤|새벽|야간|\b(?:night|midnight)\b/u],
  ['afternoon', /오후|차분|잔잔|휴식|\b(?:quiet|relax|afternoon)\b/u],
  ['study', /공부|집중|독서|과제|코딩|\bstudy\b/u],
  ['drama', /설렘|두근|사랑|연애|\b(?:love|romance)\b/u],
]

const descriptions = {
  'we-love-3min': '맨유 선수들이 오뚜기 3분 요리 상자를 들고 있는 We Love 3분 이미지',
  'man-united-curry': '맨유 선수들이 오뚜기 3분 카레 포장 속에 들어간 합성 사진',
  'man-united-shirt': '가슴에 오뚜기 로고가 붙은 빨간 맨유 유니폼',
  'man-united-curry-tasting': '맨유와 오뚜기 로고 앞에서 카레를 시식하는 남성',
  'man-united-rooney': '오뚜기 로고가 붙은 맨유 유니폼을 입고 뛰는 웨인 루니',
  'strength-training': '바벨을 힘껏 머리 위로 들어 올린 역도 선수',
  'night-walk': '밤에 가로등이 켜진 길을 건너는 사람',
  'quiet-afternoon': '오후 햇살을 받으며 조용히 쉬는 고양이',
  'drama': '서로 눈싸움하는 고양이와 강아지',
  'drive': '운전석에서 핸들을 잡은 듯한 강아지',
  'drive-window': '달리는 차 창문에 얼굴을 내민 강아지',
  'football': '축구공을 몰고 뛰는 콜리',
  'football-duke': '축구공을 독차지한 셰퍼드',
  'party': '밴드 단체 사진처럼 줄지어 선 라마들',
  'party-shades': '선글라스를 쓴 강아지',
  'nature': '귀를 바짝 세우고 카메라를 마주 보는 라마',
  'night-yawn': '입을 크게 벌려 하품하는 고양이',
  'afternoon': '키보드를 베개 삼아 자는 고양이',
  'afternoon-nap': '오래된 키보드 위에서 잠든 새끼 고양이',
  'drama-window': '유리창을 사이에 두고 마주 보는 고양이 두 마리',
}

const moodPhotos = {
  manUnited: ['we-love-3min', 'man-united-curry', 'man-united-shirt', 'man-united-curry-tasting', 'man-united-rooney'],
  football: ['football', 'football-duke'],
  drive: ['drive', 'drive-window'],
  workout: ['strength-training'],
  party: ['party', 'party-shades'],
  nature: ['nature'],
  night: ['night-walk'],
  afternoon: ['quiet-afternoon'],
  study: ['afternoon', 'afternoon-nap'],
  drama: ['drama', 'drama-window'],
}

const normalize = text => text.normalize('NFKC').toLowerCase()
const findCover = (text, rules) => rules.find(([, pattern]) => pattern.test(text))?.[0]

const cover = computed(() => {
  const title = normalize(props.title)
  const isManUnitedTitle = manUnited.test(title)
  if (isManUnitedTitle && score.test(title)) return 'man-united-curry'
  if (isManUnitedTitle && /유니폼|저지|\b(?:jersey|kit)\b/u.test(title)) return 'man-united-shirt'
  if (isManUnitedTitle && /골|세리머니|세레모니|득점|승리/u.test(title)) return 'man-united-rooney'
  const direct = findCover(title, titleScenes)
  if (direct) return direct

  const titleMood = isManUnitedTitle ? 'manUnited' : findCover(title, moodJokes)
  const tagMoods = new Set(props.tags.map(tag => findCover(normalize(tag), moodJokes)).filter(Boolean))
  const mood = titleMood || (tagMoods.size === 1 ? [...tagMoods][0] : '')
  if (!mood) return ''
  const choices = moodPhotos[mood]
  // Keep the same photo for a title across filters, sorting, and reloads.
  let hash = 0
  for (const character of props.title) hash = (Math.imul(hash, 31) + character.codePointAt(0)) >>> 0
  return choices[hash % choices.length]
})
const isAd = computed(() => moodPhotos.manUnited.includes(cover.value))
</script>

<template>
  <img v-if="cover" class="playlist-cover" :class="{
    'playlist-cover-ad': isAd,
    'playlist-cover-press-photo': cover === 'man-united-curry-tasting',
  }"
    :src="`/playlist-covers/${cover}.${isAd ? 'png' : 'jpg'}`" :alt="descriptions[cover]" loading="lazy" decoding="async" />
  <TasteMark v-else :seed="seed" />
</template>
