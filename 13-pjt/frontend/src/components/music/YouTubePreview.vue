<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { usePlayerStore } from '../../stores/player'

const props = defineProps({ videoId: String, version: Number, title: String })
const player = usePlayerStore()
const frame = ref(null)
const params = new URLSearchParams({
  enablejsapi: '1', origin: window.location.origin, playsinline: '1',
})
const url = `https://www.youtube.com/embed/${props.videoId}?${params}`
let instance, progressTimer, readyTimer, playbackTimer, disposed

const active = () => !disposed && props.version === player.version
function canAutoplay() {
  const box = frame.value.getBoundingClientRect()
  const horizontal = Math.max(0, Math.min(box.right, innerWidth) - Math.max(box.left, 0))
  const vertical = Math.max(0, Math.min(box.bottom, innerHeight) - Math.max(box.top, 0))
  return document.visibilityState === 'visible' && horizontal * vertical > box.width * box.height / 2
}

function clearPlaybackTimer() {
  clearTimeout(playbackTimer)
  playbackTimer = undefined
}

function useNativeControls() {
  clearTimeout(readyTimer)
  if (active()) player.videoNativeOnly(() => frame.value?.focus())
}

function reportFailure(target, code) {
  clearTimeout(readyTimer)
  clearPlaybackTimer()
  if (!active()) return
  player.videoError(code, id => {
    if (!active()) return
    if (canAutoplay()) {
      target.loadVideoById(id)
    } else {
      target.cueVideoById(id)
    }
  })
}

function watchPlayback(target) {
  playbackTimer ??= setTimeout(() => reportFailure(target, 'timeout'), 10000)
}

onMounted(async () => {
  try {
    const YT = await youtubeApi()
    if (!active()) return
    readyTimer = setTimeout(useNativeControls, 12000)
    instance = new YT.Player(frame.value, {
      events: {
        onReady: ({ target }) => {
          clearTimeout(readyTimer)
          if (!active()) return
          const wasNativeOnly = player.videoUsesNativeControls
          player.videoReady(target)
          if (!wasNativeOnly && canAutoplay()) target.playVideo()
          progressTimer = setInterval(() => {
            if (!active() || !player.on) return
            const duration = target.getDuration()
            if (duration > 0) player.progress = target.getCurrentTime() / duration
          }, 500)
        },
        onStateChange: ({ target, data }) => {
          if (!active()) return
          if (data === YT.PlayerState.BUFFERING) watchPlayback(target)
          else clearPlaybackTimer()
          player.on = data === YT.PlayerState.PLAYING
          if (player.on) player.message = ''
          if (data === YT.PlayerState.ENDED) player.ended()
        },
        onAutoplayBlocked: () => {
          clearPlaybackTimer()
          if (active()) player.message = '영상의 재생 버튼을 눌러 주세요.'
        },
        onError: ({ target, data }) => reportFailure(target, data),
      },
    })
  } catch {
    useNativeControls()
  }
})

onBeforeUnmount(() => {
  disposed = true
  clearInterval(progressTimer)
  clearTimeout(readyTimer)
  clearPlaybackTimer()
  instance?.destroy?.()
})
</script>

<script>
let pending

function youtubeApi() {
  if (window.YT?.Player) return Promise.resolve(window.YT)
  pending ??= new Promise((resolve, reject) => {
    const script = document.createElement('script')
    const previous = window.onYouTubeIframeAPIReady
    const timer = setTimeout(fail, 10000)

    function finish() {
      clearTimeout(timer)
      window.onYouTubeIframeAPIReady = previous
    }
    function fail() {
      finish()
      script.remove()
      reject(new Error('YouTube player unavailable'))
    }
    window.onYouTubeIframeAPIReady = () => {
      finish()
      resolve(window.YT)
      previous?.()
    }
    script.src = 'https://www.youtube.com/iframe_api'
    script.onerror = fail
    document.head.append(script)
  }).catch(error => { pending = undefined; throw error })
  return pending
}
</script>

<template>
  <div class="youtube-frame">
    <iframe ref="frame" :src="url" :title="`${title} YouTube 미리보기`"
      referrerpolicy="strict-origin-when-cross-origin"
      allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>
  </div>
</template>
