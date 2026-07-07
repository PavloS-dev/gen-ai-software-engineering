<script setup>
import { onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  state,
  fetchTickets,
  deleteTicket,
  notify,
  CATEGORIES,
  PRIORITIES,
  STATUSES,
  categoryLabel,
} from '../store/tickets'

const router = useRouter()

let debounceTimer = null
watch(
  () => ({ ...state.filters }),
  () => {
    clearTimeout(debounceTimer)
    debounceTimer = setTimeout(fetchTickets, 300)
  },
  { deep: true }
)

onMounted(fetchTickets)

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleString()
}

async function onDelete(ticket) {
  if (!confirm(`Delete ticket "${ticket.subject}"? This cannot be undone.`)) return
  try {
    await deleteTicket(ticket.id)
  } catch (err) {
    notify('error', err.message)
  }
}

function viewTicket(ticket) {
  router.push({ name: 'ticket-detail', params: { id: ticket.id } })
}
</script>

<template>
  <div>
    <div class="page-header">
      <h1>Support Tickets</h1>
      <div style="display: flex; gap: 0.5rem">
        <RouterLink class="btn" to="/import">Bulk Import</RouterLink>
        <RouterLink class="btn btn-primary" to="/tickets/new">+ New Ticket</RouterLink>
      </div>
    </div>

    <div class="filters card">
      <select v-model="state.filters.category">
        <option value="">All categories</option>
        <option v-for="c in CATEGORIES" :key="c" :value="c">{{ categoryLabel(c) }}</option>
      </select>

      <select v-model="state.filters.priority">
        <option value="">All priorities</option>
        <option v-for="p in PRIORITIES" :key="p" :value="p">{{ p }}</option>
      </select>

      <select v-model="state.filters.status">
        <option value="">All statuses</option>
        <option v-for="s in STATUSES" :key="s" :value="s">{{ s.replace('_', ' ') }}</option>
      </select>

      <input v-model="state.filters.customer_id" type="text" placeholder="Customer ID" />
      <input v-model="state.filters.tag" type="text" placeholder="Tag" />
    </div>

    <div class="card">
      <p v-if="state.loading" class="empty-state">Loading tickets…</p>
      <p v-else-if="state.tickets.length === 0" class="empty-state">
        No tickets match these filters.
      </p>
      <div v-else class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Subject</th>
              <th>Customer</th>
              <th>Category</th>
              <th>Priority</th>
              <th>Status</th>
              <th>Created</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="ticket in state.tickets" :key="ticket.id" @click="viewTicket(ticket)" style="cursor: pointer">
              <td>{{ ticket.subject }}</td>
              <td>{{ ticket.customer_name }}</td>
              <td><span class="badge badge-category">{{ categoryLabel(ticket.category) }}</span></td>
              <td><span :class="['badge', 'badge-priority-' + ticket.priority]">{{ ticket.priority }}</span></td>
              <td><span :class="['badge', 'badge-status-' + ticket.status]">{{ ticket.status.replace('_', ' ') }}</span></td>
              <td>{{ formatDate(ticket.created_at) }}</td>
              <td @click.stop>
                <RouterLink class="btn" :to="{ name: 'ticket-edit', params: { id: ticket.id } }">Edit</RouterLink>
                <button class="btn btn-danger" type="button" @click="onDelete(ticket)">Delete</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<style scoped>
td:last-child {
  display: flex;
  gap: 0.5rem;
}
</style>
