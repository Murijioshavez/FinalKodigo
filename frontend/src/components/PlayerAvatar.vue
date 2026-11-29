<script setup>
import { computed, ref, watch } from 'vue'
import { account } from '../services/api'

const props = defineProps({
  name: { type: String, required: true },
  src: String,
  size: { type: String, default: 'small' },
})
const failed = ref(false)
const source = computed(() => {
  const own = account.value?.avatar_url
  return props.src && own?.split('?')[0] === props.src.split('?')[0] ? own : props.src
})
const initials = computed(() => props.name.trim().split(/\s+/).slice(0, 2).map(word => [...word][0]).join('').toUpperCase())
watch(source, () => { failed.value = false })
</script>

<template>
  <span class="relative inline-grid shrink-0 select-none place-items-center overflow-hidden rounded-full bg-mint/15 font-bold text-mint"
    :class="size === 'large' ? 'h-24 w-24 text-2xl' : size === 'medium' ? 'h-8 w-8 text-xs' : 'h-6 w-6 text-[10px]'"
    aria-hidden="true">
    {{ initials }}
    <img v-if="source && !failed" :key="source" :src="source" alt="" loading="lazy" decoding="async"
      class="absolute inset-0 h-full w-full object-cover" @error="failed = true">
  </span>
</template>
