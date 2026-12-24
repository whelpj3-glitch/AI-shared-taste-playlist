<script setup>
// 블렌더로 렌더한 3D 그림. name은 design/art의 파일 이름입니다. 장식이라 스크린 리더는 읽지 않습니다.
const files = import.meta.glob('./art/*.webp', { eager: true, import: 'default' })
defineProps({ name: { type: String, required: true }, floating: Boolean })
</script>
<template><img class="art" :class="{ 'is-floating': floating }" :src="files[`./art/${name}.webp`]" alt="" width="420" height="420" draggable="false"></template>
