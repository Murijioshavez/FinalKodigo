<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { createTournament, publishTournament } from '../services/api'

const router = useRouter()
const name = ref('')
const mode = ref('direct')
const playerCount = ref(3)
const names = ref('')
const busy = ref(false)
const error = ref('')
const participants = computed(() => names.value.split(/\r?\n/).map(value => value.trim()).filter(Boolean))
const validCount = computed(() => Number.isSafeInteger(playerCount.value) && playerCount.value >= 3)

function generateNames() {
  if (!validCount.value) return
  error.value = ''
  names.value = Array.from({ length: playerCount.value }, (_, index) => `Jugador ${index + 1}`).join('\n')
}

async function submit() {
  error.value = ''
  if (!validCount.value) {
    error.value = 'Escribe una cantidad entera de al menos 3 jugadores.'
    return
  }
  if (mode.value === 'direct' && participants.value.length !== playerCount.value) {
    error.value = `Ingresa ${playerCount.value} nombres, uno por línea. Hay ${participants.value.length} en la lista.`
    return
  }
  busy.value = true
  try {
    const result = mode.value === 'public'
      ? await publishTournament({ name: name.value, capacity: playerCount.value })
      : await createTournament({ name: name.value, participants: participants.value })
    await router.push({ name: 'detail', params: { id: result.id } })
  } catch (failure) {
    error.value = failure.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <RouterLink :to="{ name: 'list' }" class="text-sm font-semibold text-cyan">← Torneos</RouterLink>
  <h1 class="mb-5 mt-4 text-3xl font-extrabold tracking-tight sm:mb-7 sm:text-4xl">Crear torneo</h1>
  <form class="panel max-w-2xl space-y-5" @submit.prevent="submit">
    <fieldset class="space-y-2">
      <legend class="text-sm font-bold">Inscripción</legend>
      <div class="grid gap-2 sm:grid-cols-2">
        <label class="flex cursor-pointer items-center gap-2 rounded-lg border border-line p-3 text-sm">
          <input v-model="mode" type="radio" value="direct" class="accent-mint"> Ingresar jugadores
        </label>
        <label class="flex cursor-pointer items-center gap-2 rounded-lg border border-line p-3 text-sm">
          <input v-model="mode" type="radio" value="public" class="accent-mint"> Inscripción pública
        </label>
      </div>
    </fieldset>
    <div class="grid gap-4 sm:grid-cols-[minmax(0,1fr)_12rem]">
      <label class="block space-y-2">
        <span class="text-sm font-bold">Nombre del torneo</span>
        <input v-model="name" required maxlength="80" class="field" placeholder="Copa de otoño">
      </label>
      <label class="block space-y-2">
        <span class="text-sm font-bold">{{ mode === 'public' ? 'Cupo máximo' : 'Cantidad de jugadores' }}</span>
        <input v-model.number="playerCount" type="number" inputmode="numeric" min="3" step="1" required class="field">
      </label>
    </div>
    <template v-if="mode === 'direct'">
      <button type="button" class="button-secondary" :disabled="busy || !validCount" @click="generateNames">Generar nombres</button>
      <label class="block space-y-2">
        <span class="text-sm font-bold">Participantes</span>
        <textarea v-model="names" rows="7" required class="field resize-y sm:min-h-52" aria-describedby="participant-help"></textarea>
      </label>
      <div class="flex flex-wrap items-baseline justify-between gap-x-2 gap-y-1 text-sm">
        <p id="participant-help" class="text-muted">Escribe o pega un nombre por línea.</p>
        <p role="status" class="font-semibold">{{ participants.length }} / {{ playerCount || '–' }} jugadores</p>
      </div>
    </template>
    <p v-else class="text-sm text-muted">Cualquier persona con cuenta puede inscribirse. Podrás iniciar el torneo desde 3 inscritos, aunque queden plazas libres.</p>
    <p v-if="error" role="alert" class="error">{{ error }}</p>
    <button class="button w-full sm:w-auto" :disabled="busy">
      {{ busy ? 'Guardando…' : mode === 'public' ? 'Publicar torneo' : 'Generar llave' }}
    </button>
  </form>
</template>
