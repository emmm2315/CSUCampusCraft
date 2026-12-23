<script setup lang="ts">
import { computed } from "vue";
const props = defineProps<{
  page: number;
  size: number;
  total: number;
  links?: boolean;
}>();
const emit = defineEmits<{ change: [page: number] }>();
const last = computed(() => Math.ceil(props.total / props.size));
const pages = computed(() => {
  const start = Math.max(1, Math.min(props.page - 2, last.value - 4));
  return [
    ...new Set([
      1,
      ...Array.from({ length: Math.min(5, last.value) }, (_, i) => start + i),
      last.value,
    ]),
  ];
});
</script>
<template>
  <div class="row pager" role="navigation" aria-label="分页" v-if="last > 1">
    <template v-for="(num, index) in pages" :key="num">
      <span v-if="index && num - pages[index - 1] > 1">…</span>
      <RouterLink
        v-if="links"
        class="btn"
        :class="{ primary: num === page }"
        :aria-current="page === num ? 'page' : undefined"
        :to="{ query: { ...$route.query, page: num } }"
        >{{ num }}</RouterLink
      >
      <button
        v-else
        :aria-current="page === num ? 'page' : undefined"
        :class="{ primary: num === page }"
        @click="emit('change', num)"
      >
        {{ num }}
      </button>
    </template>
  </div>
</template>
