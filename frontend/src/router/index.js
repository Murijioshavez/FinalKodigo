import { createRouter, createWebHistory } from 'vue-router'
import TournamentList from '../views/TournamentList.vue'
import TournamentCreate from '../views/TournamentCreate.vue'
import TournamentDetail from '../views/TournamentDetail.vue'
import AuthView from '../views/AuthView.vue'
import ProfileView from '../views/ProfileView.vue'
import HomeView from '../views/HomeView.vue'
import { account, loadSession } from '../services/api'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: HomeView },
    { path: '/torneos', name: 'list', component: TournamentList },
    { path: '/torneos/nuevo', name: 'create', component: TournamentCreate, meta: { auth: true } },
    { path: '/torneos/:id', name: 'detail', component: TournamentDetail, props: true },
    { path: '/iniciar-sesion', name: 'login', component: AuthView, props: { mode: 'login' } },
    { path: '/crear-cuenta', name: 'signup', component: AuthView, props: { mode: 'signup' } },
    { path: '/perfil', name: 'profile', component: ProfileView, meta: { auth: true } },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async to => {
  await loadSession()
  if (to.name === 'home' && account.value) return { name: 'list' }
  if (to.meta.auth && !account.value) return { name: 'login', query: { redirect: to.fullPath } }
})

export default router
