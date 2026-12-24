<script setup>
import { onMounted, ref, useId } from 'vue'
import { errorMessage, http } from '../../api/http'

const mood = defineModel({ type: Object, required: true })
defineProps({ placeholder: { type: String, default: '비 오는 밤 드라이브' } })
const id = useId()
const tags = ref([])
const error = ref('')

onMounted(async () => {
  try { tags.value = (await http.get('/tags/')).data }
  catch (e) { error.value = errorMessage(e) }
})
</script>

<template>
  <label :for="`${id}-mood`" class="form-label">상황을 문장으로 입력</label>
  <input :id="`${id}-mood`" v-model="mood.mood_text" class="form-control mb-3" maxlength="100" :placeholder="placeholder">
  <fieldset class="mb-3">
    <legend class="fs-6">태그 (선택, 최대 3개)</legend>
    <div v-for="tag in tags" :key="tag.id" class="form-check form-check-inline">
      <input :id="`${id}-tag-${tag.id}`" v-model="mood.tags" type="checkbox" class="form-check-input"
        :value="tag.name" :disabled="mood.tags.length >= 3 && !mood.tags.includes(tag.name)">
      <label :for="`${id}-tag-${tag.id}`" class="form-check-label">{{ tag.name }}</label>
    </div>
  </fieldset>
  <p v-if="error" class="alert alert-danger" role="alert">{{ error }}</p>
</template>
