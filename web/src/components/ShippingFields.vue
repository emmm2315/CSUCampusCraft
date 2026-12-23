<script setup lang="ts">
defineProps<{ addressBook?: boolean }>();
const name = defineModel<string>("name", { required: true });
const phone = defineModel<string>("phone", { required: true });
const address = defineModel<string>("address", { required: true });
</script>
<template>
  <label
    >收货人<input v-model="name" autocomplete="name" required maxlength="50"
  /></label>
  <label
    >电话<input
      v-model="phone"
      type="tel"
      autocomplete="tel"
      :minlength="addressBook ? 5 : 1"
      required
      maxlength="30"
  /></label>
  <label class="grow"
    >收货地址<input
      v-model="address"
      autocomplete="street-address"
      required
      maxlength="255"
  /></label>
</template>
