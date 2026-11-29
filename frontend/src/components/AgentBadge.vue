<script setup>
defineProps({ name: String })
</script>

<template>
  <span class="rounded-full border border-cyan/30 bg-cyan/10 px-2.5 py-1 text-xs font-medium text-cyan">{{ name }}</span>
</template>
