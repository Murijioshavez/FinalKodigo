<script setup>
import { onMounted, ref } from 'vue'
import { listTournaments } from '../services/api'

const tournaments = ref([])
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try { tournaments.value = await listTournaments() }
  catch (failure) { error.value = failure.message }
  finally { loading.value = false }
})
</script>

<template>
  <header class="tournament-hero panel relative mb-6 overflow-hidden sm:mb-8 sm:p-10">
    <div aria-hidden="true" class="hero-bracket pointer-events-none absolute inset-y-0 right-0 w-1/2"></div>
    <div class="relative space-y-3">
      <h1 class="page-title">Torneos</h1>
      <p class="max-w-md text-sm text-muted sm:text-base">Organiza tu próxima llave o encuentra un torneo para jugar.</p>
    </div>
  </header>
  <p v-if="loading" role="status" class="text-muted">Cargando torneos…</p>
  <p v-else-if="error" role="alert" class="error">{{ error }}</p>
  <div v-else-if="!tournaments.length" class="panel max-w-xl">
    <h2 class="text-xl font-bold">Aún no hay torneos</h2>
    <p class="my-4 text-muted">Agrega participantes para generar tu primera llave de eliminación directa.</p>
    <RouterLink class="button-secondary" to="/torneos/nuevo">Crear tu primer torneo</RouterLink>
  </div>
  <ul v-else class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
    <li v-for="tournament in tournaments" :key="tournament.id">
      <RouterLink :to="{ name: 'detail', params: { id: tournament.id } }" class="panel group block h-full hover:border-cyan/70 motion-safe:transition-colors">
        <span class="mb-3 inline-block rounded-full px-2.5 py-1 text-xs font-semibold"
          :class="tournament.status === 'open' ? 'bg-mint/15 text-mint' : 'bg-cyan/10 text-cyan'">
          {{ tournament.status === 'open' ? 'Inscripción abierta' : 'Llave generada' }}
        </span>
        <h2 class="break-words text-xl font-bold tracking-tight">{{ tournament.name }}</h2>
        <p v-if="tournament.status === 'open'" class="mt-2 text-sm text-muted">
          {{ tournament.participants.length }} / {{ tournament.capacity }} inscritos
        </p>
        <p v-else class="mt-2 text-sm text-muted">{{ tournament.participants.length }} participantes · {{ tournament.byes }} BYEs</p>
        <span class="mt-5 inline-block text-sm font-semibold text-cyan group-hover:underline">
          {{ tournament.status === 'open' ? 'Ver inscripción →' : 'Ver llave →' }}
        </span>
      </RouterLink>
    </li>
  </ul>
</template>
