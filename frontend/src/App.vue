<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { account, logout } from './services/api'
import PlayerAvatar from './components/PlayerAvatar.vue'

const theme = ref(document.documentElement.dataset.theme)
const router = useRouter()
const sessionError = ref('')
const leaving = ref(false)

async function signOut() {
  leaving.value = true
  sessionError.value = ''
  try {
    await logout()
    await router.replace({ name: 'home' })
  } catch (failure) {
    sessionError.value = failure.message
  } finally {
    leaving.value = false
  }
}

function setTheme(value) {
  theme.value = value
  document.documentElement.dataset.theme = value
  document.querySelector('meta[name="theme-color"]').content = value === 'light' ? '#f5f4fa' : '#111024'
  try { localStorage.setItem('bracketmaker-theme', value) } catch {}
}
</script>

<template>
  <header class="border-b border-line/70 bg-panel/90">
    <div class="shell flex min-h-16 flex-wrap items-center justify-between gap-x-5 gap-y-3 py-3">
      <RouterLink class="flex items-center gap-2 text-lg font-extrabold tracking-tight" :to="{ name: account ? 'list' : 'home' }">
        <span aria-hidden="true" class="brand-mark inline-grid h-9 w-9 place-items-center rounded-xl"></span> Bracketmaker
      </RouterLink>
      <div class="inline-flex rounded-lg border border-line bg-canvas p-0.5 sm:order-3" role="group" aria-label="Tema">
        <button type="button" class="theme-option" :aria-pressed="theme === 'light'" @click="setTheme('light')">Claro</button>
        <button type="button" class="theme-option" :aria-pressed="theme === 'dark'" @click="setTheme('dark')">Oscuro</button>
      </div>
      <nav class="flex basis-full flex-wrap items-center justify-between gap-3 sm:ml-auto sm:basis-auto sm:justify-start" aria-label="Principal">
        <RouterLink class="nav-link" :to="{ name: 'list' }">Torneos</RouterLink>
        <RouterLink v-if="account" class="button" to="/torneos/nuevo">Crear torneo</RouterLink>
        <RouterLink v-else class="button" :to="{ name: 'login' }">Iniciar sesión</RouterLink>
        <RouterLink v-if="account" class="nav-link flex items-center gap-2" :to="{ name: 'profile' }">
          <PlayerAvatar :name="account.username" :src="account.avatar_url" /> Perfil
        </RouterLink>
        <button v-if="account" class="nav-link" type="button" :disabled="leaving" @click="signOut">Cerrar sesión</button>
      </nav>
    </div>
  </header>
  <main id="main-content" class="shell py-6 sm:py-10 lg:py-12">
    <p v-if="sessionError" role="alert" class="error mb-4">{{ sessionError }}</p>
    <RouterView :key="$route.path" />
  </main>
</template>
