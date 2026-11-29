<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import AgentBadge from '../components/AgentBadge.vue'
import BracketTree from '../components/BracketTree.vue'
import TournamentRegistration from '../components/TournamentRegistration.vue'
import { getHealth, getTournament, processAgent, registerPlayer, saveWinner, startTournament, unregisterPlayer } from '../services/api'

const props = defineProps({ id: String })
const bracket = ref(null)
const error = ref('')
const busy = ref(false)
const agentError = ref('')
const trace = ref(null)
const writeKey = ref('')
const celebratedMatch = ref(null)
const announcedWinner = ref('')
const autoSync = ref(false)
const jiraPolling = ref(false)
const jiraErrors = computed(() => bracket.value?.matches.filter(match => match.jira_error) ?? [])
let pollTimer
let lobbyTimer
let pollRun = 0
let mounted = true
const issueStates = {
  preview: 'Vista previa', created: 'Creado', sending: 'Envío iniciado', review: 'Requiere revisión',
  unconfigured: 'Jira sin configurar', deferred: 'Pendiente de sincronizar', rejected: 'Rechazado', skipped: 'Omitido',
  stale: 'Pendiente de actualizar',
}

onMounted(async () => {
  try {
    const [result, health] = await Promise.all([getTournament(props.id), getHealth().catch(() => null)])
    if (!mounted) return
    bracket.value = result
    autoSync.value = health?.jira_auto_sync === true
    pollJira()
  }
  catch (failure) { error.value = failure.message }
})
onUnmounted(() => {
  mounted = false
  clearInterval(lobbyTimer)
  stopPolling()
})

watch(() => bracket.value?.status, status => {
  clearInterval(lobbyTimer)
  if (status !== 'open') return
  lobbyTimer = setInterval(async () => {
    if (busy.value) return
    const current = bracket.value
    try {
      const result = await getTournament(props.id)
      if (mounted && !busy.value && bracket.value === current) bracket.value = result
    } catch { /* El siguiente intervalo reintenta la lectura. */ }
  }, 5000)
})

function stopPolling() {
  pollRun += 1
  clearTimeout(pollTimer)
  jiraPolling.value = false
}

function pollJira(recordedMatch) {
  stopPolling()
  if (!mounted || !autoSync.value || bracket.value?.status !== 'started') return
  const run = pollRun
  const waiting = () => bracket.value?.matches.some(match => !match.jira_error && (
    ['sending', 'stale'].includes(match.jira_state) ||
    (match.jira_state === 'new' && (match.status === 'ready' || match.id === recordedMatch))
  ))
  let remaining = 20
  async function refresh() {
    if (run !== pollRun) return
    try {
      const result = await getTournament(props.id)
      if (run !== pollRun) return
      bracket.value = result
    } catch {
      if (run !== pollRun) return
    }
    schedule()
  }
  function schedule() {
    jiraPolling.value = remaining > 0 && waiting()
    if (jiraPolling.value) {
      remaining -= 1
      pollTimer = setTimeout(refresh, 1500)
    }
  }
  schedule()
}

async function updateRegistration(action) {
  error.value = ''
  busy.value = true
  try {
    bracket.value = await action()
    pollJira()
  } catch (failure) {
    error.value = failure.message
  } finally {
    busy.value = false
  }
}

async function winner(match, player) {
  stopPolling()
  error.value = ''
  busy.value = true
  const wasCompleted = bracket.value.matches.find(item => item.id === match)?.status === 'completed'
  celebratedMatch.value = null
  try {
    bracket.value = await saveWinner(props.id, match, player)
    celebratedMatch.value = match
    announcedWinner.value = wasCompleted ? `Ganador actualizado: ${player}.` : `Ganó ${player}.`
    trace.value = null
    pollJira(match)
  } catch (failure) {
    error.value = failure.message
  } finally {
    busy.value = false
  }
}

async function runAgent(action) {
  stopPolling()
  agentError.value = ''
  busy.value = true
  try {
    const key = action === 'sync'
      ? writeKey.value.replace(/^JIRA_WRITE_KEY\s*=\s*/, '').replace(/^(['"])(.*)\1$/, '$2')
      : undefined
    trace.value = await processAgent(props.id, action, key)
    if (action === 'sync') bracket.value = await getTournament(props.id)
  } catch (failure) {
    agentError.value = failure.message
  } finally {
    if (action === 'sync') writeKey.value = ''
    busy.value = false
    pollJira()
  }
}
</script>

<template>
  <RouterLink :to="{ name: 'list' }" class="text-sm font-semibold text-cyan">← Torneos</RouterLink>
  <p v-if="error" role="alert" class="error mt-4">{{ error }}</p>
  <p v-if="!bracket && !error" role="status" class="mt-4 text-muted">Cargando llave…</p>
  <div v-if="bracket" class="mt-4 space-y-8">
    <header>
      <h1 class="page-title break-words">{{ bracket.name }}</h1>
      <p v-if="bracket.status === 'open'" class="mt-2 text-mint">Inscripción pública</p>
      <p v-else class="mt-2 text-muted">{{ bracket.participants.length }} participantes · {{ bracket.size }} plazas · {{ bracket.byes }} BYEs</p>
    </header>
    <TournamentRegistration v-if="bracket.status === 'open'" :bracket="bracket" :busy="busy"
      @register="updateRegistration(() => registerPlayer(id))"
      @withdraw="updateRegistration(() => unregisterPlayer(id))"
      @start="updateRegistration(() => startTournament(id))" />
    <template v-else>
      <p class="sr-only" role="status">{{ announcedWinner }}</p>
      <BracketTree :bracket="bracket" :busy="busy" :editable="bracket.can_manage" :celebrated-match="celebratedMatch" @winner="winner" />
    </template>
    <section v-if="bracket.status === 'started'" class="panel space-y-4" aria-labelledby="agent-title">
      <h2 id="agent-title" class="text-2xl font-bold">Agente y Jira</h2>
      <p v-if="autoSync" class="text-sm text-muted">Jira se sincroniza automáticamente al crear la llave y al registrar o corregir resultados.</p>
      <p v-if="jiraPolling" class="text-sm text-cyan" role="status">Comprobando la sincronización con Jira…</p>
      <ul v-if="jiraErrors.length" class="space-y-2" role="status">
        <li v-for="match in jiraErrors" :key="match.id" class="error">{{ match.jira_key || match.id }} · {{ match.jira_error }}</li>
      </ul>
      <div class="flex flex-wrap gap-2">
        <button class="button-secondary" :disabled="busy" @click="runAgent('inspect')">Auditar llave</button>
        <button class="button-secondary" :disabled="busy" @click="runAgent('preview')">Previsualizar issues</button>
      </div>
      <details v-if="bracket.can_manage" :open="!autoSync">
        <summary class="cursor-pointer text-sm font-semibold">Sincronización manual</summary>
        <form class="mt-3 grid gap-2 sm:grid-cols-[minmax(0,24rem)_max-content] sm:items-end" @submit.prevent="runAgent('sync')">
          <label class="block min-w-0 space-y-1 text-sm">
            <span>Clave de Bracketmaker</span>
            <input v-model.trim="writeKey" type="password" autocomplete="off" required class="field" aria-describedby="jira-key-help">
          </label>
          <button class="button" :disabled="busy">Sincronizar con Jira</button>
          <p id="jira-key-help" class="text-xs text-muted sm:col-span-2">Puedes pegar el valor o la línea completa de <code>JIRA_WRITE_KEY</code> de tu archivo <code>.env</code>.</p>
        </form>
      </details>
      <p v-if="agentError" class="error" role="alert">{{ agentError }}</p>
      <div v-if="trace" class="space-y-4" aria-live="polite">
        <div class="flex flex-wrap gap-2">
          <AgentBadge v-for="skill in trace.applied_skills" :key="skill" :name="skill" />
        </div>
        <ul v-if="trace.issues.length" class="space-y-2">
          <li v-for="issue in trace.issues" :key="issue.match_id" class="rounded-lg bg-elevated p-3 text-sm">
            <strong class="block break-words">{{ issue.summary }}</strong>
            <span class="text-muted">{{ issueStates[issue.state] || issue.state }} · {{ issue.priority }}<template v-if="issue.jira_key"> · {{ issue.jira_key }}</template></span>
            <p v-if="issue.message" class="mt-1 text-gold">{{ issue.message }}</p>
          </li>
        </ul>
        <p v-else-if="trace.applied_skills.length > 1" class="text-sm text-muted">No hay partidos listos para sincronizar.</p>
        <details class="rounded-lg bg-canvas p-3">
          <summary class="cursor-pointer text-sm font-bold">Trazabilidad del agente</summary>
          <pre class="mt-3 overflow-auto text-xs text-muted">{{ JSON.stringify(trace.agent_trace, null, 2) }}</pre>
        </details>
      </div>
    </section>
  </div>
</template>
