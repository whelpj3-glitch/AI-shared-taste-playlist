<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useCommunityStore } from '../stores/community'
import { useAccountsStore } from '../stores/accounts'
import { errorMessage } from '../api/http'
import TrackCard from '../components/music/TrackCard.vue'
import PlayAll from '../components/music/PlayAll.vue'
import CommentList from '../components/community/CommentList.vue'

const route = useRoute()
const router = useRouter()
const community = useCommunityStore()
const accounts = useAccountsStore()
const detail = ref(null)
const error = ref('')
const content = ref('')
const commentEdit = ref(null)
const commentError = ref('')
const title = ref('')
const busy = ref(false)
const playlistId = computed(() => route.params.id)
const contributors = computed(() => new Map(detail.value?.member_ratio.map(member => [member.user_id, member.nickname])))
const queue = computed(() => detail.value?.tracks.map(item => item.track))
const percent = new Intl.NumberFormat('ko-KR', { style: 'percent', maximumFractionDigits: 1 })

watch([playlistId, () => accounts.key], async ([id], _, onCleanup) => {
  const request = new AbortController()
  onCleanup(() => request.abort())
  detail.value = null
  content.value = ''
  commentEdit.value = null
  commentError.value = ''
  error.value = ''
  if (!id) return

  try {
    const result = await community.load(id, request.signal)
    if (request.signal.aborted) return
    detail.value = result
    title.value = result.title
  } catch (e) {
    if (!request.signal.aborted) error.value = errorMessage(e)
  }
}, { immediate: true })

async function act(request, apply, feedback = error) {
  if (busy.value || !detail.value) return
  const playlist = detail.value
  const id = playlistId.value
  busy.value = true
  feedback.value = ''
  try {
    const result = await request(id)
    if (detail.value === playlist && id === playlistId.value) await apply(result)
  } catch (e) {
    if (detail.value === playlist && id === playlistId.value) feedback.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}

function saveTitle() {
  return act(id => community.update(id, { title: title.value }), result => {
    detail.value.title = result.title
    title.value = result.title
  })
}

function togglePublic() {
  return act(id => community.update(id, { is_public: !detail.value.is_public }), result => {
    detail.value.is_public = result.is_public
  })
}

function removePlaylist() {
  if (busy.value || !detail.value || detail.value.owner_id !== accounts.me?.id) return
  if (!window.confirm(`“${detail.value.title}” 플레이리스트를 삭제할까요?\n삭제하면 되돌릴 수 없습니다.`)) return
  return act(id => community.remove(id), () => router.push({ name: 'me', query: { tab: 'playlists' } }))
}

function toggleLike() {
  return act(id => community.like(id), result => Object.assign(detail.value, result))
}

function addComment() {
  return act(id => community.comment(id, content.value), comment => {
    detail.value.comments.push(comment)
    content.value = ''
  }, commentError)
}

function saveComment() {
  if (!commentEdit.value) return
  const { id: commentId, content } = commentEdit.value
  return act(id => community.updateComment(id, commentId, content), updated => {
    detail.value.comments = detail.value.comments.map(comment => comment.id === updated.id ? updated : comment)
    commentEdit.value = null
  }, commentError)
}

function removeComment(commentId) {
  if (busy.value || !window.confirm('이 댓글을 삭제할까요?\n삭제하면 되돌릴 수 없습니다.')) return
  return act(id => community.removeComment(id, commentId), () => {
    detail.value.comments = detail.value.comments.filter(comment => comment.id !== commentId)
    if (commentEdit.value?.id === commentId) commentEdit.value = null
  }, commentError)
}
</script>

<template>
  <section>
    <p v-if="error" class="alert alert-danger" role="alert">{{ error }}</p>
    <h1 v-if="!detail" class="h3">플레이리스트 상세</h1>
    <p v-if="!detail && !error" role="status">불러오는 중…</p>
    <div v-if="detail" class="pl">
      <div class="pl-info">
        <PlayAll class="pl-cover" :tracks="queue" :label="detail.title" />
        <div>
          <h1 class="h3">{{ detail.title }}</h1>
          <p class="text-secondary">{{ detail.is_public ? '공개' : '비공개' }} · {{ detail.tracks.length }}곡<span v-if="detail.mood_tags.length"> · {{ detail.mood_tags.join(', ') }}</span></p>
          <div class="d-flex flex-wrap gap-2 mb-3">
            <button type="button" class="btn btn-outline-primary" :class="{ active: detail.liked }"
              :aria-pressed="detail.liked" :disabled="!accounts.key || busy" @click="toggleLike">
              좋아요 {{ detail.like_count }}
            </button>
            <button v-if="detail.owner_id === accounts.me?.id" type="button" class="btn btn-outline-secondary" :disabled="busy" @click="togglePublic">
              {{ detail.is_public ? '비공개로 전환' : '커뮤니티에 공개' }}
            </button>
            <button v-if="detail.owner_id === accounts.me?.id" type="button" class="btn btn-outline-danger" :disabled="busy" @click="removePlaylist">
              플레이리스트 삭제
            </button>
          </div>
          <form v-if="detail.owner_id === accounts.me?.id" class="mb-4" @submit.prevent="saveTitle">
            <label for="playlist-title" class="form-label">제목 바꾸기</label>
            <div class="d-flex gap-2">
              <input id="playlist-title" v-model.trim="title" class="form-control" maxlength="100" required :disabled="busy">
              <button type="submit" class="btn btn-outline-secondary text-nowrap" :disabled="busy || !title || title === detail.title">저장</button>
            </div>
          </form>
          <template v-if="detail.member_ratio.length">
            <h2 class="h5">멤버별 반영 비율</h2>
            <ul class="share-bars">
              <li v-for="member in detail.member_ratio" :key="member.user_id" :style="{ '--v': member.ratio * 100 }">
                <span>{{ member.nickname || member.user_id }}</span><b>{{ percent.format(member.ratio) }}</b>
              </li>
            </ul>
          </template>
        </div>
      </div>
      <div class="pl-main">
        <section>
          <h2 class="h5">곡 목록</h2>
          <p v-if="!detail.tracks.length">등록된 곡이 없습니다.</p>
          <div class="pl-tracks">
            <TrackCard v-for="item in detail.tracks" :key="item.track.id" :track="item.track" :queue="queue" :queue-label="detail.title">
              <span v-if="item.contributors.length" class="taste">{{ item.contributors.map(id => contributors.get(id) || id).join(', ') }} 취향</span>{{ item.reason }}
            </TrackCard>
          </div>
        </section>
        <section>
          <h2 class="h5">댓글</h2>
          <p v-if="commentError" class="alert alert-danger" role="alert">{{ commentError }}</p>
          <CommentList v-model:edit="commentEdit" :comments="detail.comments" :busy="busy"
            @save="saveComment" @remove="removeComment" />
          <form v-if="accounts.key" @submit.prevent="addComment">
            <label for="comment" class="form-label">댓글 내용</label>
            <div class="d-flex gap-2">
              <input id="comment" v-model.trim="content" class="form-control" required maxlength="1000" :disabled="busy">
              <button type="submit" class="btn btn-primary text-nowrap" :disabled="busy || !content">작성</button>
            </div>
          </form>
          <RouterLink v-else :to="{ name: 'login', query: { redirect: route.fullPath } }">로그인하고 댓글이나 좋아요 남기기</RouterLink>
        </section>
      </div>
    </div>
  </section>
</template>
