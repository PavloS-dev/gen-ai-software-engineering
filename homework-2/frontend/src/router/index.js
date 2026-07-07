import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/', name: 'ticket-list', component: () => import('../views/TicketListView.vue') },
  { path: '/tickets/new', name: 'ticket-create', component: () => import('../views/TicketFormView.vue') },
  { path: '/tickets/:id', name: 'ticket-detail', component: () => import('../views/TicketDetailView.vue'), props: true },
  { path: '/tickets/:id/edit', name: 'ticket-edit', component: () => import('../views/TicketFormView.vue'), props: true },
  { path: '/import', name: 'ticket-import', component: () => import('../views/ImportView.vue') },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
