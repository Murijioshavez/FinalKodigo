<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { account } from '../services/api'
import PlayerAvatar from './PlayerAvatar.vue'

const props = defineProps({ bracket: Object, busy: Boolean })
defineEmits(['register', 'withdraw', 'start'])
const route = useRoute()
const sharing = ref('')
const full = computed(() => props.bracket.participants.length >= props.bracket.capacity)

async function copyLink() {
  try {
    await navigator.clipboard.writeText(window.location.href)
    sharing.value = 'Enlace copiado.'
  } catch {
    sharing.value = 'Puedes copiar el enlace desde la barra de direcciones.'
  }
}
</script>

<template>
  <section class="panel max-w-3xl space-y-5" aria-labelledby="registration-title">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h2 id="registration-title" class="text-2xl font-bold">Inscripciones</h2>
      <button class="button-secondary" type="button" @click="copyLink">Copiar enlace</button>
    </div>
    <p v-if="sharing" role="status" class="text-sm text-muted">{{ sharing }}</p>
    <div class="space-y-2">
      <p class="text-sm font-semibold">{{ bracket.participants.length }} de {{ bracket.capacity }} plazas ocupadas</p>
      <progress class="h-2 w-full overflow-hidden rounded-full" :value="bracket.participants.length"
        :max="bracket.capacity" aria-label="Plazas ocupadas"></progress>
    </div>
    <div v-if="bracket.registered_name" class="flex flex-wrap items-center gap-3 rounded-xl bg-mint/10 p-3">
      <p class="min-w-0 flex-1 break-words text-sm font-semibold text-mint">Inscripción confirmada como {{ bracket.registered_name }}.</p>
      <button type="button" class="button-secondary" :disabled="busy" @click="$emit('withdraw')">Revocar inscripción</button>
    </div>
    <p v-else-if="full" class="text-sm text-muted">Ya se llenaron todas las plazas.</p>
    <RouterLink v-else-if="!account" class="button" :to="{ name: 'login', query: { redirect: route.fullPath } }">
      Iniciar sesión para inscribirme
    </RouterLink>
    <div v-else class="flex flex-wrap items-center gap-3">
      <button type="button" class="button" :disabled="busy" @click="$emit('register')">Inscribirme</button>
      <p class="min-w-0 break-words text-sm text-muted">Entrarás como <strong class="text-ink">{{ account.username }}</strong>.</p>
    </div>
    <ul v-if="bracket.participants.length" class="grid gap-2 sm:grid-cols-2" aria-label="Jugadores inscritos">
      <li v-for="player in bracket.participants" :key="player" class="flex min-w-0 items-center gap-2 rounded-lg bg-elevated px-3 py-2 text-sm">
        <PlayerAvatar :name="player" :src="bracket.avatars?.[player]" />
        <span class="min-w-0 break-words">{{ player }}</span>
      </li>
    </ul>
    <div v-if="bracket.can_manage" class="space-y-3 border-t border-line pt-4">
      <p class="text-sm text-muted">
        {{ bracket.participants.length < 3
          ? 'Se necesitan al menos 3 inscritos para iniciar.'
          : 'Al iniciar se cierran las inscripciones y se genera la llave con los jugadores actuales.' }}
      </p>
      <button class="button" type="button" :disabled="busy || bracket.participants.length < 3" @click="$emit('start')">
        Iniciar torneo
      </button>
    </div>
  </section>
</template>
