<script setup lang="ts">
import { ref } from "vue";
defineProps<{ title: string; message: string }>();
const emit = defineEmits<{ confirm: [] }>();
const dialog = ref<HTMLDialogElement>();
</script>
<template>
  <button type="button" @click="dialog?.showModal()">{{ title }}</button>
  <dialog ref="dialog" :aria-label="title">
    <h3>{{ title }}</h3>
    <p>{{ message }}</p>
    <form method="dialog" class="row">
      <button autofocus>返回</button>
      <button class="primary" @click="emit('confirm')">确认{{ title }}</button>
    </form>
  </dialog>
</template>
