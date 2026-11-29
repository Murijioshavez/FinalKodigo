<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { authenticate } from '../services/api'

const props = defineProps({ mode: { type: String, required: true } })
const route = useRoute()
const router = useRouter()
const username = ref('')
const password = ref('')
const busy = ref(false)
const error = ref('')
const signup = computed(() => props.mode === 'signup')
const title = computed(() => signup.value ? 'Crear cuenta' : 'Iniciar sesión')

async function submit() {
  busy.value = true
  error.value = ''
  try {
    await authenticate(props.mode, { username: username.value, password: password.value })
    const redirect = route.query.redirect
    await router.replace(typeof redirect === 'string' && /^\/(?![\/\\])/.test(redirect) ? redirect : { name: 'list' })
  } catch (failure) {
    error.value = failure.message
  } finally {
    password.value = ''
    busy.value = false
  }
}
</script>

<template>
  <h1 class="mb-5 text-3xl font-extrabold tracking-tight sm:text-4xl">{{ title }}</h1>
  <div class="panel max-w-lg space-y-5">
    <form class="space-y-4" @submit.prevent="submit">
      <label class="block space-y-2">
        <span class="text-sm font-bold">Usuario</span>
        <input v-model.trim="username" class="field" type="text" autocomplete="username" autocapitalize="none"
          spellcheck="false" required minlength="3" maxlength="24" pattern="[A-Za-z0-9_]{3,24}"
          :aria-describedby="signup ? 'username-help' : undefined">
      </label>
      <p v-if="signup" id="username-help" class="text-xs text-muted">De 3 a 24 caracteres: letras sin tildes, números o guion bajo.</p>
      <label class="block space-y-2">
        <span class="text-sm font-bold">Contraseña</span>
        <input v-model="password" class="field" type="password" required
          :autocomplete="signup ? 'new-password' : 'current-password'" :minlength="signup ? 8 : undefined">
      </label>
      <p v-if="error" role="alert" class="error">{{ error }}</p>
      <button class="button w-full sm:w-auto" :disabled="busy">{{ busy ? 'Procesando…' : title }}</button>
    </form>
    <RouterLink class="inline-block text-sm font-semibold text-cyan"
      :to="{ name: signup ? 'login' : 'signup', query: route.query }">
      {{ signup ? 'Ir a iniciar sesión' : 'Crear una cuenta' }}
    </RouterLink>
  </div>
</template>
