import { createRouter, createWebHistory } from 'vue-router'
import DefaultLayout from '@/layouts/DefaultLayout.vue'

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
        { path: 'canvas', name: 'canvas', component: () => import('@/views/CanvasView.vue') },
        { path: 'model3d', name: 'model3d', component: () => import('@/views/Model3DView.vue') },
        { path: 'agent', name: 'agent', component: () => import('@/views/AgentView.vue') },
        { path: 'world', name: 'world', component: () => import('@/views/WorldView.vue') },
      ],
    },
  ],
})

export default router
