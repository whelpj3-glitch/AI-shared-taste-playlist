<script setup>
// 헤드폰을 쓰고 고개를 흔드는 이모지. 움직임을 줄인 기기에서는 멈춘 그림을 보여 줍니다.
import still from './art/mascot.webp'
import loop from './art/mascot-loop.webp'
</script>
<template>
  <picture class="mascot">
    <source media="(prefers-reduced-motion: reduce)" :srcset="still">
    <img class="art" :src="loop" alt="" width="560" height="560" draggable="false">
  </picture>
</template>
