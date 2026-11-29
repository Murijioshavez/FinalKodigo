import { shallowRef } from 'vue'

export const account = shallowRef(null)
let sessionRequest
let sessionLoaded = false

async function request(path, { method = 'GET', body, writeKey, file } = {}, retry = true) {
  const headers = {}
  if (body) headers['Content-Type'] = 'application/json'
  if (file) headers['Content-Type'] = 'application/octet-stream'
  if (writeKey) headers['X-Jira-Write-Key'] = writeKey
  const options = {
    method, headers, body: file ?? (body ? JSON.stringify(body) : undefined),
  }
  let response = await fetch('/api' + path, options)
  if (response.status === 401 && retry && (!path.startsWith('/auth/') || path.startsWith('/auth/profile')) && await restoreSession()) {
    response = await fetch('/api' + path, options)
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = data?.detail
    throw new Error(typeof detail === 'string' ? detail
      : Array.isArray(detail) ? detail.map(({ msg }) => msg).join(' · ')
      : `La API respondió con HTTP ${response.status}.`)
  }
  return data
}

export function restoreSession() {
  if (!sessionRequest) {
    sessionRequest = request('/auth/session', { method: 'POST' })
      .then(result => { account.value = result.account; return result.account })
      .finally(() => { sessionRequest = null })
  }
  return sessionRequest
}

export async function loadSession() {
  if (sessionLoaded) return
  try { await restoreSession() } catch { /* Public routes can open during an auth outage. */ }
  sessionLoaded = true
}

export async function authenticate(mode, body) {
  const result = await request(`/auth/${mode}`, { method: 'POST', body })
  account.value = result.account
  return result
}

export async function logout() {
  await request('/auth/logout', { method: 'POST' })
  account.value = null
}

export async function updateProfile(username) {
  const result = await request('/auth/profile', { method: 'PATCH', body: { username } })
  account.value = { ...result.account, avatar_url: account.value?.avatar_url ?? result.account.avatar_url }
}

export async function updateAvatar(file) {
  const result = await request('/auth/profile/avatar', { method: file ? 'PUT' : 'DELETE', file })
  account.value = { ...result.account, avatar_url: `${result.account.avatar_url}?v=${Date.now()}` }
}

export const listTournaments = () => request('/tournaments')
export const getHealth = () => request('/health')
export const getTournament = (id) => request(`/tournaments/${id}`)
export const createTournament = (body) => request('/tournaments', { method: 'POST', body })
export const publishTournament = (body) => request('/tournaments/publish', { method: 'POST', body })
export const registerPlayer = (id) => request(`/tournaments/${id}/registrations`, { method: 'POST' })
export const unregisterPlayer = (id) => request(`/tournaments/${id}/registrations`, { method: 'DELETE' })
export const startTournament = (id) => request(`/tournaments/${id}/start`, { method: 'POST' })
export const saveWinner = (id, match, winner) =>
  request(`/tournaments/${id}/matches/${match}/winner`, { method: 'PATCH', body: { winner } })
export const processAgent = (id, action, writeKey) =>
  request('/agent/process', { method: 'POST', body: { tournament_id: id, action }, writeKey })
