import { createRouter, createWebHistory } from 'vue-router'
import DefaultLayout from '@/layouts/DefaultLayout.vue'
import { useUserStore } from '@/stores/user'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
    },
    {
      path: '/',
      component: DefaultLayout,
      children: [
        { path: '', name: 'dashboard', component: () => import('@/views/DashboardView.vue') },
        { path: 'create', name: 'create', component: () => import('@/views/CreateView.vue') },
        { path: 'chat', name: 'chat', component: () => import('@/views/ChatView.vue') },
        { path: 'assets', name: 'assets', component: () => import('@/views/AssetsView.vue') },
        { path: 'settings', name: 'settings', component: () => import('@/views/SettingsView.vue') },
        {
          path: 'canvas',
          name: 'canvas',
          component: () => import('@/views/CanvasView.vue'),
          meta: { immersive: true },
        },
        { path: 'model3d', name: 'model3d', component: () => import('@/views/Model3DView.vue') },
        { path: 'agent', name: 'agent', component: () => import('@/views/AgentView.vue') },
        {
          path: 'agent/scenes',
          name: 'agent-scenes',
          component: () => import('@/views/AgentScenesView.vue'),
        },
        {
          path: 'world',
          name: 'world',
          component: () => import('@/views/WorldView.vue'),
          meta: { immersive: true },
        },
        { path: 'keys', name: 'keys', component: () => import('@/views/ApiKeysView.vue') },
        { path: 'billing', name: 'billing', component: () => import('@/views/BillingView.vue') },
        { path: 'usage', name: 'usage', component: () => import('@/views/UsageView.vue') },
        { path: 'tickets', name: 'tickets', component: () => import('@/views/TicketsView.vue') },
        {
          path: 'admin',
          component: () => import('@/views/admin/AdminLayout.vue'),
          meta: { requiresAdmin: true },
          children: [
            { path: '', name: 'admin-overview', component: () => import('@/views/admin/AdminOverview.vue') },
            { path: 'models', name: 'admin-models', component: () => import('@/views/admin/AdminModels.vue') },
            { path: 'assets', name: 'admin-assets', component: () => import('@/views/admin/AdminAssets.vue') },
            { path: 'upstreams', name: 'admin-upstreams', component: () => import('@/views/admin/AdminUpstreams.vue') },
            { path: 'users', name: 'admin-users', component: () => import('@/views/admin/AdminUsers.vue') },
            { path: 'calls', name: 'admin-calls', component: () => import('@/views/admin/AdminCalls.vue') },
            { path: 'cards', name: 'admin-cards', component: () => import('@/views/admin/AdminCards.vue') },
            { path: 'plans', name: 'admin-plans', component: () => import('@/views/admin/AdminPlans.vue') },
            { path: 'tickets', name: 'admin-tickets', component: () => import('@/views/admin/AdminTickets.vue') },
          ],
        },
      ],
    },
  ],
})

router.beforeEach(async (to) => {
  if (!to.matched.some((r) => r.meta.requiresAdmin)) return true

  const userStore = useUserStore()
  if (!userStore.token) return { path: '/login', query: { redirect: to.fullPath } }

  if (!userStore.user) {
    try {
      await userStore.fetchMe()
    } catch {
      return { path: '/login', query: { redirect: to.fullPath } }
    }
  }
  if (!userStore.user?.is_superuser) return { path: '/' }
  return true
})

export default router
