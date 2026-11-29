<script setup>
import { ref } from 'vue'
import PlayerAvatar from '../components/PlayerAvatar.vue'
import { account, updateAvatar, updateProfile } from '../services/api'

const username = ref(account.value?.username ?? '')
const file = ref(null)
const picker = ref(null)
const busy = ref(false)
const error = ref('')
const message = ref('')

async function save(operation, success) {
  busy.value = true
  error.value = ''
  message.value = ''
  try {
    await operation()
    username.value = account.value.username
    message.value = success
  } catch (failure) {
    error.value = failure.message
  } finally {
    busy.value = false
  }
}

function savePhoto() {
  if (!file.value) return
  if (file.value.size > 4 * 1024 * 1024) {
    error.value = 'La foto debe pesar como máximo 4 MB.'
    message.value = ''
    return
  }
  save(async () => {
    await updateAvatar(file.value)
    file.value = null
    picker.value.value = ''
  }, 'Foto actualizada.')
}

function removePhoto() {
  save(async () => {
    await updateAvatar()
    file.value = null
    picker.value.value = ''
  }, 'Foto retirada.')
}
</script>

<template>
  <section v-if="account" class="mx-auto max-w-3xl space-y-6">
    <h1 class="page-title">Mi perfil</h1>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="message" class="rounded-xl bg-mint/10 px-4 py-3 text-sm font-semibold text-mint" role="status">{{ message }}</p>
    <div class="panel grid gap-5 sm:grid-cols-[auto_1fr] sm:items-start">
      <PlayerAvatar :name="account.username" :src="account.avatar_url" size="large" />
      <form class="min-w-0 space-y-3" @submit.prevent="savePhoto">
        <label class="block space-y-2 text-sm font-semibold">
          <span>Foto de perfil</span>
          <input ref="picker" type="file" accept="image/jpeg,image/png,image/webp" class="field file:mr-3 file:rounded-md file:border-0 file:bg-elevated file:px-3 file:py-1.5 file:text-sm file:text-ink"
            @change="file = $event.target.files[0] ?? null">
        </label>
        <p class="text-sm text-muted">JPG, PNG o WebP, hasta 4 MB. Visible junto a tu nombre en las llaves.</p>
        <div class="flex flex-wrap gap-2">
          <button class="button" :disabled="busy || !file">Guardar foto</button>
          <button type="button" class="button-secondary" :disabled="busy" @click="removePhoto">Retirar foto</button>
        </div>
      </form>
    </div>
    <form class="panel space-y-4" @submit.prevent="save(() => updateProfile(username), 'Usuario actualizado.')">
      <label class="block max-w-md space-y-2 text-sm font-semibold">
        <span>Nombre de usuario</span>
        <input v-model.trim="username" class="field" autocomplete="username" autocapitalize="none" spellcheck="false"
          pattern="[A-Za-z0-9_]{3,24}" minlength="3" maxlength="24" required aria-describedby="profile-username-help">
      </label>
      <p id="profile-username-help" class="text-sm text-muted">Se usa al iniciar sesión y en tus próximas inscripciones. Tus inscripciones anteriores conservan su nombre.</p>
      <button class="button" :disabled="busy || username.toLowerCase() === account.username">Guardar usuario</button>
    </form>
  </section>
</template>
