<script setup>
defineProps({ comments: { type: Array, default: () => [] }, busy: Boolean })
defineEmits(['save', 'remove'])
const edit = defineModel('edit')
</script>
<template>
  <p v-if="!comments.length" class="text-secondary">아직 댓글이 없습니다.</p>
  <ul v-else class="comments">
    <li v-for="comment in comments" :key="comment.id">
      <strong class="d-block">{{ comment.user }}</strong>
      <form v-if="comment.can_edit && edit?.id === comment.id" class="mt-2" @submit.prevent="$emit('save')">
        <label :for="`comment-edit-${comment.id}`" class="form-label">댓글 수정 내용</label>
        <textarea :id="`comment-edit-${comment.id}`" v-model.trim="edit.content"
          class="form-control" rows="2" maxlength="1000" required :disabled="busy"></textarea>
        <div class="d-flex flex-wrap gap-2 mt-2">
          <button type="submit" class="btn btn-primary btn-sm" :disabled="busy || !edit.content || edit.content === comment.content">댓글 저장</button>
          <button type="button" class="btn btn-outline-secondary btn-sm" :disabled="busy" @click="edit = null">취소</button>
        </div>
      </form>
      <template v-else>
        <div class="text-break" style="white-space: pre-wrap">{{ comment.content }}</div>
        <div v-if="comment.can_edit" class="d-flex flex-wrap gap-2 mt-2">
          <button type="button" class="btn btn-outline-secondary btn-sm" :disabled="busy"
            @click="edit = { id: comment.id, content: comment.content }">댓글 수정</button>
          <button type="button" class="btn btn-outline-danger btn-sm" :disabled="busy"
            @click="$emit('remove', comment.id)">댓글 삭제</button>
        </div>
      </template>
    </li>
  </ul>
</template>
