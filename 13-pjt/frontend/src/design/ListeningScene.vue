<script setup>
import lavenderListener from './art/listening/lavender.png'
import tealListener from './art/listening/teal.png'
import coralListener from './art/listening/coral.png'
import sageListener from './art/listening/sage.png'

const listeners = [lavenderListener, tealListener, coralListener, sageListener]
</script>

<template>
  <div class="listening-scene" aria-hidden="true">
    <div class="listening-floor"></div>
    <div v-for="image in listeners" :key="image" class="listener">
      <img :src="image" alt="" decoding="async" draggable="false">
    </div>
  </div>
</template>

<style scoped>
.listening-scene {
  position: relative;
  isolation: isolate;
  width: min(100%, 40rem);
  aspect-ratio: 2.7;
  margin: 0 auto;
  pointer-events: none;
}

.listening-floor {
  position: absolute;
  inset: 45% 10% 8%;
  transform: skewX(-29deg) rotate(-9deg);
  border-radius: 27%;
  background: linear-gradient(145deg, color-mix(in srgb, var(--surface) 76%, transparent), var(--inset));
  box-shadow: inset 0 1px 0 var(--hi), .3rem .7rem 1.3rem rgb(var(--shade) / .12);
}

.listener {
  position: absolute;
  bottom: var(--listener-depth);
  left: var(--listener-left);
  width: 27%;
  height: var(--listener-height);
}

.listener:nth-of-type(2) { --listener-left: 6%; --listener-depth: 18%; --listener-height: 73%; --tempo: 2.5s; --delay: -.9s; }
.listener:nth-of-type(3) { --listener-left: 29%; --listener-depth: 33%; --listener-height: 66%; --tempo: 2.9s; --delay: -1.5s; }
.listener:nth-of-type(4) { --listener-left: 46%; --listener-depth: 10%; --listener-height: 76%; --tempo: 3.1s; --delay: -.7s; }
.listener:nth-of-type(5) { --listener-left: 68%; --listener-depth: 27%; --listener-height: 69%; --tempo: 2.65s; --delay: -1.8s; }

.listener::before {
  content: '';
  position: absolute;
  inset: auto 13% 0;
  height: .65rem;
  border-radius: 50%;
  background: rgb(var(--shade) / .24);
  filter: blur(.3rem);
}

.listener img {
  display: block;
  position: relative;
  width: 100%;
  height: 100%;
  object-fit: contain;
  object-position: center bottom;
  transform-origin: 50% 88%;
  animation: listen-to-the-beat var(--tempo) ease-in-out var(--delay) infinite;
}

@keyframes listen-to-the-beat {
  0%, 100% { transform: translateY(0) rotate(-1.3deg); }
  37% { transform: translateY(-3.5%) rotate(1.8deg); }
  59% { transform: translateY(-.6%) rotate(.7deg); }
}

@media (prefers-reduced-motion: reduce) {
  .listener img { animation: none; }
}
</style>
