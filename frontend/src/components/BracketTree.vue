<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import MatchCard from './MatchCard.vue'
import PlayerAvatar from './PlayerAvatar.vue'

const props = defineProps({ bracket: Object, busy: Boolean, celebratedMatch: String, editable: Boolean })
defineEmits(['winner'])
const region = ref(null)
const championPanel = ref(null)

const rounds = computed(() => {
  const count = Math.log2(props.bracket.size)
  const groups = Array.from({ length: count }, (_, index) => ({
    title: ['Final', 'Semifinales', 'Cuartos de final'][count - index - 1] || `Ronda ${index + 1}`,
    matches: [],
  }))
  for (const match of props.bracket.matches) groups[match.round - 1].matches.push(match)
  return groups
})
const final = computed(() => rounds.value.at(-1)?.matches[0])
const champion = computed(() => final.value?.status === 'completed' ? final.value.winner : null)
const celebrateChampion = computed(() => Boolean(champion.value && final.value.id === props.celebratedMatch))

function showRound(index) {
  const round = region.value?.querySelector(`[data-round="${index}"]`)
  const target = round?.querySelector('[data-ready]') ?? round?.querySelector('article')
  target?.scrollIntoView({ block: 'nearest', inline: 'start' })
  target?.focus({ preventScroll: true })
}

watch(celebrateChampion, async celebrating => {
  if (!celebrating) return
  await nextTick()
  championPanel.value?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
})
</script>

<template>
  <section aria-labelledby="bracket-title">
    <h2 id="bracket-title" class="mb-1 text-2xl font-bold">Llave eliminatoria</h2>
    <p v-if="editable" class="mb-4 text-sm text-muted">Selecciona un jugador para registrar su victoria. Para corregir un resultado, selecciona al otro jugador del partido.</p>
    <nav class="mb-3 flex flex-wrap gap-2" :class="{ 'lg:hidden': bracket.size <= 16 }" aria-label="Ir a una ronda">
      <button v-for="(round, index) in rounds" :key="round.title" type="button"
        class="button-secondary" @click="showRound(index)">{{ round.title }}</button>
    </nav>
    <div ref="region" tabindex="0" class="max-h-[70svh] overflow-auto rounded-xl border border-line bg-elevated/40 p-3 sm:p-4"
      :class="{ 'lg:max-h-none': bracket.size <= 16 }" role="region" aria-label="Rondas de la llave">
      <div class="flex min-w-max gap-7">
        <section v-for="(round, index) in rounds" :key="round.title" :data-round="index" class="flex w-48 flex-none flex-col sm:w-56">
          <h3 class="mb-3 border-b border-line pb-2 font-bold text-cyan">{{ round.title }}</h3>
          <div class="flex flex-1 flex-col">
            <div v-for="match in round.matches" :key="match.id"
              class="relative flex items-center" :style="{ height: (164 * 2 ** index) + 'px' }">
              <div v-if="index > 0" aria-hidden="true" class="pointer-events-none absolute -left-7 top-1/4 h-1/2 w-3.5 border-y border-r border-line">
                <div class="absolute left-full top-1/2 w-3.5 border-t border-line"></div>
              </div>
              <div class="w-full">
                <MatchCard :match="match" :busy="busy" :editable="editable" :avatars="bracket.avatars" :celebrate="match.id === celebratedMatch"
                  @winner="$emit('winner', match.id, $event)" />
              </div>
            </div>
          </div>
        </section>
        <aside class="flex min-w-52 flex-1 flex-col sm:min-w-64">
          <h3 class="mb-3 border-b border-line pb-2 font-bold text-gold">Campeón</h3>
          <div class="relative flex flex-1 items-center">
            <div aria-hidden="true" class="absolute -left-7 top-1/2 w-7 border-t"
              :class="champion ? 'border-gold' : 'border-line'"></div>
            <div ref="championPanel" class="w-full max-w-sm rounded-2xl border p-5 sm:p-6" role="status"
              :class="champion ? 'champion-card border-gold/60' : 'border-line bg-panel'">
              <PlayerAvatar v-if="champion" :name="champion" :src="bracket.avatars?.[champion]" size="medium" class="mb-3" />
              <p v-if="champion" class="break-words text-3xl font-extrabold leading-none tracking-tight text-gold sm:text-5xl"
                :class="{ 'champion-reveal': celebrateChampion }">{{ champion }}</p>
              <p v-else class="text-sm text-muted">Se decide en la final.</p>
            </div>
          </div>
        </aside>
      </div>
    </div>
  </section>
</template>
