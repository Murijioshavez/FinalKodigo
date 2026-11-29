<script setup>
import PlayerAvatar from './PlayerAvatar.vue'

defineProps({ match: Object, busy: Boolean, celebrate: Boolean, editable: Boolean, avatars: Object })
defineEmits(['winner'])

const statuses = { bye: 'BYE', pending: 'Pendiente', ready: 'Listo', completed: 'Completado' }
</script>

<template>
  <article tabindex="-1" :data-ready="match.status === 'ready' ? '' : undefined"
    class="rounded-lg border border-line bg-panel p-3 shadow-sm"
    :class="{ 'winner-reveal': celebrate }">
    <div class="mb-2 flex justify-between gap-2 text-xs text-muted">
      <span>Partido {{ match.position }}</span>
      <span :class="{ 'text-gold': match.status === 'bye', 'text-mint': match.status === 'ready' }">{{ statuses[match.status] }}</span>
    </div>
    <div v-for="(player, index) in match.players" :key="index"
      class="mt-1 flex min-h-9 items-center gap-2 rounded-lg bg-elevated px-2 py-1.5 text-sm"
      :class="{ 'bg-mint/10': player && match.winner === player }">
      <PlayerAvatar v-if="player" :name="player" :src="avatars?.[player]" />
      <button v-if="editable && (match.status === 'ready' || (match.status === 'completed' && match.winner !== player))"
        type="button" class="line-clamp-2 min-w-0 flex-1 break-words text-left hover:text-mint"
        :disabled="busy" :title="player"
        :aria-label="`${match.status === 'completed' ? 'Cambiar ganador a' : 'Registrar como ganador'}: ${player}`"
        @click="$emit('winner', player)">
        {{ player }}
      </button>
      <span v-else class="line-clamp-2 min-w-0 break-words" :title="player" :class="{ 'font-bold text-mint': player && match.winner === player }">
        {{ player || (match.status === 'bye' ? 'Pase directo' : `Ganador de ${match.sources?.[index]}`) }}
      </span>
    </div>
    <p v-if="match.jira_key" class="mt-2 text-xs text-cyan">{{ match.jira_key }}</p>
  </article>
</template>
