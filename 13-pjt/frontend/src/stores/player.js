import { defineStore } from 'pinia'
import { http, errorMessage } from '../api/http'

const audio = new Audio()
audio.preload = 'none'
let lookup
let video
let focusVideo

export const usePlayerStore = defineStore('player', {
  state: () => ({
    track: null, queue: [], label: '', on: false, progress: 0, message: '',
    source: '', sourceChoice: '', videoId: '', videoAlternates: [], triedVideos: [], videoBlocked: false,
    expandedSearch: false, loading: false, version: 0, videoUsesNativeControls: false,
  }),
  getters: {
    index: state => state.queue.findIndex(track => track.id === state.track?.id),
    wound() { return this.queue.length ? (Math.max(this.index, 0) + this.progress) / this.queue.length : 0 },
  },
  actions: {
    toggle(track, queue = [track], label = track.title) {
      if (this.track?.id === track.id) {
        if (this.loading) return
        if (this.videoBlocked) return this.load(track)
        if (this.source === 'youtube') {
          if (!video) return focusVideo?.()
          return this.on ? video.pauseVideo() : video.playVideo()
        }
        if (this.source) return this.on ? audio.pause() : this.playAudio()
        return this.load(track)
      }
      this.queue = queue
      this.label = label
      return this.load(track)
    },
    toggleItunes(track, queue, label) {
      if (!track.preview_url) return
      if (this.track?.id === track.id && this.source === 'itunes') {
        return this.on ? audio.pause() : this.playAudio()
      }
      this.queue = queue
      this.label = label
      this.track = track
      return this.fallbackAudio()
    },
    clearMedia() {
      this.version++
      lookup?.abort()
      video?.stopVideo()
      video = undefined
      focusVideo = undefined
      audio.pause()
      audio.removeAttribute('src')
      audio.load()
      Object.assign(this, {
        source: '', sourceChoice: '', videoId: '', videoAlternates: [], triedVideos: [], videoBlocked: false,
        expandedSearch: false, videoUsesNativeControls: false,
        on: false, loading: false, progress: 0, message: '',
      })
    },
    async load(track) {
      this.clearMedia()
      this.track = track
      this.loading = true
      const request = new AbortController()
      lookup = request
      try {
        const { data } = await http.get(`/tracks/${track.id}/preview/`, { signal: request.signal, timeout: 18000 })
        if (request.signal.aborted) return
        if (data.youtube_id) {
          this.source = 'youtube'
          this.videoId = data.youtube_id
          this.triedVideos = [data.youtube_id]
          this.videoAlternates = data.youtube_alternates ?? []
        } else {
          await this.fallbackAudio()
        }
      } catch (error) {
        if (!request.signal.aborted) this.blockVideo(errorMessage(error))
      } finally {
        if (!request.signal.aborted && this.source !== 'youtube') this.loading = false
      }
    },
    async fallbackAudio() {
      const track = this.track
      this.clearMedia()
      if (!track.preview_url && !track.audio_url) {
        this.message = '미리들을 수 있는 재생 주소가 없습니다.'
        return
      }
      this.source = track.preview_url ? 'itunes' : 'jamendo'
      audio.src = track.preview_url || track.audio_url
      await this.playAudio()
    },
    async playAudio() {
      const version = this.version
      this.message = ''
      try {
        await audio.play()
      } catch (error) {
        if (version === this.version && error.name !== 'AbortError') {
          this.message = '재생하지 못했습니다. 재생 버튼을 다시 눌러 주세요.'
        }
      }
    },
    videoReady(instance) {
      video = instance
      focusVideo = undefined
      this.videoUsesNativeControls = false
      this.loading = false
    },
    videoNativeOnly(focus) {
      focusVideo = focus
      this.videoUsesNativeControls = true
      this.loading = false
      this.message = 'YouTube 영상의 재생 버튼으로 재생할 수 있어요.'
    },
    async videoError(code, playCandidate) {
      this.on = false
      if (playCandidate && [2, 5, 100, 101, 150, 'timeout'].includes(code)) {
        if (this.expandedSearch && this.loading) return

        if (!this.videoAlternates.length && !this.expandedSearch) {
          this.expandedSearch = true
          this.loading = true
          const request = new AbortController()
          lookup = request
          try {
            const { data } = await http.get(`/tracks/${this.track.id}/preview/`, {
              params: { more: 1 }, signal: request.signal, timeout: 18000,
            })
            if (request.signal.aborted) return
            const candidates = [data.youtube_id, ...(data.youtube_alternates ?? [])]
            this.videoAlternates = [...new Set(candidates)].filter(id => id && !this.triedVideos.includes(id))
          } catch {
            if (request.signal.aborted) return
          } finally {
            if (!request.signal.aborted) this.loading = false
          }
        }

        const next = this.videoAlternates.shift()
        if (next) {
          this.progress = 0
          this.triedVideos.push(next)
          playCandidate(next)
          return
        }
      }
      const message = [101, 150].includes(code)
        ? 'YouTube에서 이 곡의 사이트 내 재생을 제한했습니다.'
        : code === 'timeout'
          ? 'YouTube 영상이 제한 시간 안에 재생을 시작하지 못했습니다.'
          : 'YouTube 플레이어에 연결하거나 이 곡을 재생할 수 없습니다.'
      this.blockVideo(message)
    },
    blockVideo(message) {
      this.version++
      video = undefined
      focusVideo = undefined
      this.videoUsesNativeControls = false
      this.videoBlocked = true
      this.on = false
      this.loading = false
      this.message = message
    },
    ended() {
      this.on = false
      if (this.index < this.queue.length - 1) return this.move(1)
      this.progress = 0
      if (this.source !== 'youtube') audio.currentTime = 0
    },
    move(step) {
      const track = this.queue[this.index + step]
      if (track) return this.load(track)
    },
    stop() {
      this.clearMedia()
      Object.assign(this, { track: null, queue: [], label: '' })
    },
    connect() {
      const playingAudio = () => this.source === 'itunes' || this.source === 'jamendo'
      audio.onplay = () => { if (playingAudio()) this.on = true }
      audio.onpause = () => { if (playingAudio()) this.on = false }
      audio.ontimeupdate = () => { if (playingAudio() && audio.duration) this.progress = audio.currentTime / audio.duration }
      audio.onended = () => { if (playingAudio()) this.ended() }
      audio.onerror = () => { if (playingAudio()) this.message = '이 곡을 재생하지 못했습니다.' }
    },
  },
})
