<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import * as api from '../api/client'
import { deleteTicket, classifyTicket, notify, categoryLabel } from '../store/tickets'

const props = defineProps({ id: String })
const route = useRoute()
const router = useRouter()

const ticket = ref(null)
const loading = ref(true)
const notFound = ref(false)
const classifying = ref(false)
const lastClassification = ref(null)

async function load() {
  loading.value = true
  notFound.value = false
  try {
    ticket.value = await api.getTicket(props.id || route.params.id)
  } catch (err) {
    if (err.status === 404) notFound.value = true
    else notify('error', err.message)
  } finally {
    loading.value = false
  }
}

onMounted(load)

function formatDate(value) {
  if (!value) return '—'
  return new Date(value).toLocaleString()
}

async function onDelete() {
  if (!confirm(`Delete ticket "${ticket.value.subject}"? This cannot be undone.`)) return
  try {
    await deleteTicket(ticket.value.id)
    router.push({ name: 'ticket-list' })
  } catch (err) {
    notify('error', err.message)
  }
}

async function onClassify() {
  classifying.value = true
  try {
    lastClassification.value = await classifyTicket(ticket.value.id)
    await load()
  } catch (err) {
    notify('error', err.message)
  } finally {
    classifying.value = false
  }
}
</script>

<template>
  <div>
    <p v-if="loading" class="empty-state">Loading ticket…</p>

    <div v-else-if="notFound" class="card empty-state">
      <p>Ticket not found.</p>
      <RouterLink class="btn" to="/">Back to tickets</RouterLink>
    </div>

    <template v-else-if="ticket">
      <div class="page-header">
        <h1>{{ ticket.subject }}</h1>
        <div style="display: flex; gap: 0.5rem">
          <button class="btn" type="button" :disabled="classifying" @click="onClassify">
            {{ classifying ? 'Classifying…' : 'Run Auto-Classify' }}
          </button>
          <RouterLink class="btn" :to="{ name: 'ticket-edit', params: { id: ticket.id } }">Edit</RouterLink>
          <button class="btn btn-danger" type="button" @click="onDelete">Delete</button>
        </div>
      </div>

      <div class="card" style="margin-bottom: 1.25rem">
        <dl class="detail-grid">
          <div>
            <dt>Customer</dt>
            <dd>{{ ticket.customer_name }} ({{ ticket.customer_email }})</dd>
          </div>
          <div>
            <dt>Customer ID</dt>
            <dd>{{ ticket.customer_id }}</dd>
          </div>
          <div>
            <dt>Category</dt>
            <dd><span class="badge badge-category">{{ categoryLabel(ticket.category) }}</span></dd>
          </div>
          <div>
            <dt>Priority</dt>
            <dd><span :class="['badge', 'badge-priority-' + ticket.priority]">{{ ticket.priority }}</span></dd>
          </div>
          <div>
            <dt>Status</dt>
            <dd><span :class="['badge', 'badge-status-' + ticket.status]">{{ ticket.status.replace('_', ' ') }}</span></dd>
          </div>
          <div>
            <dt>Assigned To</dt>
            <dd>{{ ticket.assigned_to || '—' }}</dd>
          </div>
          <div>
            <dt>Created</dt>
            <dd>{{ formatDate(ticket.created_at) }}</dd>
          </div>
          <div>
            <dt>Updated</dt>
            <dd>{{ formatDate(ticket.updated_at) }}</dd>
          </div>
          <div>
            <dt>Resolved</dt>
            <dd>{{ formatDate(ticket.resolved_at) }}</dd>
          </div>
          <div>
            <dt>Tags</dt>
            <dd>{{ ticket.tags.length ? ticket.tags.join(', ') : '—' }}</dd>
          </div>
        </dl>

        <dt style="font-size: 0.8rem; color: var(--color-text-muted); margin-bottom: 0.2rem">Description</dt>
        <p style="white-space: pre-wrap">{{ ticket.description }}</p>
      </div>

      <div class="card" style="margin-bottom: 1.25rem">
        <h2>Metadata</h2>
        <dl class="detail-grid">
          <div>
            <dt>Source</dt>
            <dd>{{ ticket.metadata?.source || '—' }}</dd>
          </div>
          <div>
            <dt>Browser</dt>
            <dd>{{ ticket.metadata?.browser || '—' }}</dd>
          </div>
          <div>
            <dt>Device Type</dt>
            <dd>{{ ticket.metadata?.device_type || '—' }}</dd>
          </div>
        </dl>
      </div>

      <div class="card">
        <h2>Classification</h2>
        <p v-if="!ticket.classification_source" class="empty-state" style="padding: 1rem 0">
          Not yet classified. Click "Run Auto-Classify" above.
        </p>
        <dl v-else class="detail-grid">
          <div>
            <dt>Source</dt>
            <dd>{{ ticket.classification_source }}</dd>
          </div>
          <div>
            <dt>Confidence</dt>
            <dd>{{ ticket.classification_confidence }}</dd>
          </div>
          <div style="grid-column: 1 / -1">
            <dt>Reasoning</dt>
            <dd>{{ ticket.classification_reasoning }}</dd>
          </div>
          <div style="grid-column: 1 / -1">
            <dt>Keywords Found</dt>
            <dd>{{ (ticket.classification_keywords || []).join(', ') || '—' }}</dd>
          </div>
        </dl>
      </div>
    </template>
  </div>
</template>
