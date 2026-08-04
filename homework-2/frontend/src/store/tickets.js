import { reactive } from 'vue'
import * as api from '../api/client'

const CATEGORY_LABELS = {
  account_access: 'Account Access',
  technical_issue: 'Technical Issue',
  billing_question: 'Billing Question',
  feature_request: 'Feature Request',
  bug_report: 'Bug Report',
  other: 'Other',
}

export const CATEGORIES = Object.keys(CATEGORY_LABELS)
export const PRIORITIES = ['urgent', 'high', 'medium', 'low']
export const STATUSES = ['new', 'in_progress', 'waiting_customer', 'resolved', 'closed']
export const SOURCES = ['web_form', 'email', 'api', 'chat', 'phone']
export const DEVICE_TYPES = ['desktop', 'mobile', 'tablet']

export function categoryLabel(category) {
  return CATEGORY_LABELS[category] || category
}

export const state = reactive({
  tickets: [],
  loading: false,
  filters: { category: '', priority: '', status: '', customer_id: '', tag: '' },
  notification: null, // { type: 'success' | 'error', message: string }
})

export function notify(type, message) {
  state.notification = { type, message }
}

export function clearNotification() {
  state.notification = null
}

export async function fetchTickets() {
  state.loading = true
  try {
    state.tickets = await api.listTickets({ ...state.filters, limit: 200 })
  } catch (err) {
    notify('error', err.message)
  } finally {
    state.loading = false
  }
}

export async function createTicket(payload, autoClassify) {
  const ticket = await api.createTicket(payload, autoClassify)
  notify('success', `Ticket "${ticket.subject}" created.`)
  return ticket
}

export async function updateTicket(id, payload) {
  const ticket = await api.updateTicket(id, payload)
  notify('success', 'Ticket updated.')
  return ticket
}

export async function deleteTicket(id) {
  await api.deleteTicket(id)
  state.tickets = state.tickets.filter((t) => t.id !== id)
  notify('success', 'Ticket deleted.')
}

export async function classifyTicket(id) {
  const result = await api.autoClassifyTicket(id)
  notify('success', `Classified as ${categoryLabel(result.category)} / ${result.priority}.`)
  return result
}

export async function importTickets(file, format, autoClassify) {
  const summary = await api.importTickets(file, format, autoClassify)
  notify(
    summary.failed > 0 ? 'error' : 'success',
    `Imported ${summary.successful}/${summary.total} tickets (${summary.failed} failed).`
  )
  return summary
}
