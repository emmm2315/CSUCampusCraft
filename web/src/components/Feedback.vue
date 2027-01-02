<script setup lang="ts">
import { useSession } from "../store";
const { notice, busy, retryPath } = useSession();
</script>
<template>
  <div v-if="busy" class="activity" role="status" aria-label="正在处理"></div>
  <div v-if="notice" class="notice" role="status">
    <span>{{ notice }}</span
    ><button type="button" @click="notice = ''" aria-label="关闭提示">
      关闭
    </button>
    <a class="btn" v-if="retryPath" :href="retryPath">重新加载</a>
    <button
      v-else-if="/失败|变化|过期|重试|不可用/.test(notice)"
      @click="$router.go(0)"
    >
      重新加载
    </button>
  </div>
</template>
