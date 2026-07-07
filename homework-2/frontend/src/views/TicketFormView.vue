<script setup>
import { reactive, ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import * as api from '../api/client'
import {
  createTicket,
  updateTicket,
  notify,
  CATEGORIES,
  PRIORITIES,
  STATUSES,
  SOURCES,
  DEVICE_TYPES,
  categoryLabel,
} from '../store/tickets'

const route = useRoute()
const router = useRouter()

const isEdit = computed(() => Boolean(route.params.id))
const loading = ref(isEdit.value)
const submitting = ref(false)

const form = reactive({
  customer_id: '',
  customer_email: '',
  customer_name: '',
  subject: '',
  description: '',
  category: '',
  priority: '',
  status: 'new',
  assigned_to: '',
  tags: '',
  metadata_source: '',
  metadata_browser: '',
  metadata_device_type: '',
})

const autoClassifyOnCreate = ref(false)
const errors = reactive({})

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

function validate() {
  Object.keys(errors).forEach((k) => delete errors[k])

  if (!form.customer_id.trim()) errors.customer_id = 'Customer ID is required.'
  if (!form.customer_email.trim()) errors.customer_email = 'Email is required.'
  else if (!EMAIL_RE.test(form.customer_email)) errors.customer_email = 'Enter a valid email address.'
  if (!form.customer_name.trim()) errors.customer_name = 'Customer name is required.'
  if (!form.subject.trim()) errors.subject = 'Subject is required.'
  else if (form.subject.length > 200) errors.subject = 'Subject must be 200 characters or fewer.'
  if (form.description.trim().length < 10) errors.description = 'Description must be at least 10 characters.'
  else if (form.description.length > 2000) errors.description = 'Description must be 2000 characters or fewer.'

  return Object.keys(errors).length === 0
}

onMounted(async () => {
  if (!isEdit.value) return
  try {
    const ticket = await api.getTicket(route.params.id)
    form.customer_id = ticket.customer_id
    form.customer_email = ticket.customer_email
    form.customer_name = ticket.customer_name
    form.subject = ticket.subject
    form.description = ticket.description
    form.category = ticket.category
    form.priority = ticket.priority
    form.status = ticket.status
    form.assigned_to = ticket.assigned_to || ''
    form.tags = (ticket.tags || []).join(', ')
    form.metadata_source = ticket.metadata?.source || ''
    form.metadata_browser = ticket.metadata?.browser || ''
    form.metadata_device_type = ticket.metadata?.device_type || ''
  } catch (err) {
    notify('error', err.message)
  } finally {
    loading.value = false
  }
})

function buildPayload() {
  const payload = {
    customer_id: form.customer_id.trim(),
    customer_email: form.customer_email.trim(),
    customer_name: form.customer_name.trim(),
    subject: form.subject.trim(),
    description: form.description.trim(),
    assigned_to: form.assigned_to.trim() || null,
    tags: form.tags
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean),
    metadata: {
      source: form.metadata_source || null,
      browser: form.metadata_browser.trim() || null,
      device_type: form.metadata_device_type || null,
    },
  }
  if (form.category) payload.category = form.category
  if (form.priority) payload.priority = form.priority
  if (isEdit.value) payload.status = form.status
  return payload
}

async function onSubmit() {
  if (!validate()) return
  submitting.value = true
  try {
    if (isEdit.value) {
      const ticket = await updateTicket(route.params.id, buildPayload())
      router.push({ name: 'ticket-detail', params: { id: ticket.id } })
    } else {
      const ticket = await createTicket(buildPayload(), autoClassifyOnCreate.value)
      router.push({ name: 'ticket-detail', params: { id: ticket.id } })
    }
  } catch (err) {
    notify('error', err.message)
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div>
    <h1>{{ isEdit ? 'Edit Ticket' : 'New Ticket' }}</h1>

    <p v-if="loading" class="empty-state">Loading ticket…</p>

    <form v-else class="card" @submit.prevent="onSubmit">
      <div class="form-row">
        <div class="field">
          <label for="customer_id">Customer ID *</label>
          <input id="customer_id" v-model="form.customer_id" type="text" :class="{ invalid: errors.customer_id }" />
          <span v-if="errors.customer_id" class="field-error">{{ errors.customer_id }}</span>
        </div>
        <div class="field">
          <label for="customer_email">Customer Email *</label>
          <input id="customer_email" v-model="form.customer_email" type="email" :class="{ invalid: errors.customer_email }" />
          <span v-if="errors.customer_email" class="field-error">{{ errors.customer_email }}</span>
        </div>
      </div>

      <div class="field">
        <label for="customer_name">Customer Name *</label>
        <input id="customer_name" v-model="form.customer_name" type="text" :class="{ invalid: errors.customer_name }" />
        <span v-if="errors.customer_name" class="field-error">{{ errors.customer_name }}</span>
      </div>

      <div class="field">
        <label for="subject">Subject * (max 200 chars)</label>
        <input id="subject" v-model="form.subject" type="text" maxlength="200" :class="{ invalid: errors.subject }" />
        <span v-if="errors.subject" class="field-error">{{ errors.subject }}</span>
      </div>

      <div class="field">
        <label for="description">Description * (10–2000 chars)</label>
        <textarea id="description" v-model="form.description" :class="{ invalid: errors.description }"></textarea>
        <span v-if="errors.description" class="field-error">{{ errors.description }}</span>
      </div>

      <div class="form-row">
        <div class="field">
          <label for="category">Category</label>
          <select id="category" v-model="form.category">
            <option value="">Auto (let classifier decide)</option>
            <option v-for="c in CATEGORIES" :key="c" :value="c">{{ categoryLabel(c) }}</option>
          </select>
        </div>
        <div class="field">
          <label for="priority">Priority</label>
          <select id="priority" v-model="form.priority">
            <option value="">Auto (let classifier decide)</option>
            <option v-for="p in PRIORITIES" :key="p" :value="p">{{ p }}</option>
          </select>
        </div>
      </div>

      <div class="form-row" v-if="isEdit">
        <div class="field">
          <label for="status">Status</label>
          <select id="status" v-model="form.status">
            <option v-for="s in STATUSES" :key="s" :value="s">{{ s.replace('_', ' ') }}</option>
          </select>
        </div>
        <div class="field">
          <label for="assigned_to">Assigned To</label>
          <input id="assigned_to" v-model="form.assigned_to" type="text" />
        </div>
      </div>

      <div class="field">
        <label for="tags">Tags (comma-separated)</label>
        <input id="tags" v-model="form.tags" type="text" placeholder="login, urgent" />
      </div>

      <div class="form-row">
        <div class="field">
          <label for="metadata_source">Source</label>
          <select id="metadata_source" v-model="form.metadata_source">
            <option value="">—</option>
            <option v-for="s in SOURCES" :key="s" :value="s">{{ s }}</option>
          </select>
        </div>
        <div class="field">
          <label for="metadata_device_type">Device Type</label>
          <select id="metadata_device_type" v-model="form.metadata_device_type">
            <option value="">—</option>
            <option v-for="d in DEVICE_TYPES" :key="d" :value="d">{{ d }}</option>
          </select>
        </div>
      </div>

      <div class="field">
        <label for="metadata_browser">Browser</label>
        <input id="metadata_browser" v-model="form.metadata_browser" type="text" />
      </div>

      <label v-if="!isEdit" style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 1rem">
        <input v-model="autoClassifyOnCreate" type="checkbox" />
        Auto-classify this ticket immediately after creation
      </label>

      <div class="form-actions">
        <button class="btn btn-primary" type="submit" :disabled="submitting">
          {{ submitting ? 'Saving…' : isEdit ? 'Save Changes' : 'Create Ticket' }}
        </button>
        <RouterLink class="btn" to="/">Cancel</RouterLink>
      </div>
    </form>
  </div>
</template>
