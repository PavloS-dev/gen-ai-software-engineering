<script setup>
import { ref } from 'vue'
import { importTickets, notify } from '../store/tickets'

const file = ref(null)
const format = ref('csv')
const autoClassify = ref(false)
const importing = ref(false)
const summary = ref(null)

const EXT_TO_FORMAT = { csv: 'csv', json: 'json', xml: 'xml' }

function onFileChange(event) {
  const selected = event.target.files[0] || null
  file.value = selected
  if (selected) {
    const ext = selected.name.split('.').pop().toLowerCase()
    if (EXT_TO_FORMAT[ext]) format.value = EXT_TO_FORMAT[ext]
  }
}

async function onSubmit() {
  if (!file.value) {
    notify('error', 'Choose a CSV, JSON, or XML file first.')
    return
  }
  importing.value = true
  summary.value = null
  try {
    summary.value = await importTickets(file.value, format.value, autoClassify.value)
  } catch (err) {
    notify('error', err.message)
  } finally {
    importing.value = false
  }
}
</script>

<template>
  <div>
    <h1>Bulk Import Tickets</h1>

    <form class="card" style="margin-bottom: 1.25rem" @submit.prevent="onSubmit">
      <div class="field">
        <label for="file">File (CSV, JSON, or XML)</label>
        <input id="file" type="file" accept=".csv,.json,.xml" @change="onFileChange" />
      </div>

      <div class="form-row">
        <div class="field">
          <label for="format">Format</label>
          <select id="format" v-model="format">
            <option value="csv">CSV</option>
            <option value="json">JSON</option>
            <option value="xml">XML</option>
          </select>
        </div>
        <label style="display: flex; align-items: center; gap: 0.5rem; margin-top: 1.6rem">
          <input v-model="autoClassify" type="checkbox" />
          Auto-classify every imported ticket
        </label>
      </div>

      <div class="form-actions">
        <button class="btn btn-primary" type="submit" :disabled="importing">
          {{ importing ? 'Importing…' : 'Import' }}
        </button>
        <RouterLink class="btn" to="/">Back to tickets</RouterLink>
      </div>
    </form>

    <div v-if="summary" class="card">
      <h2>Import Summary</h2>
      <div class="detail-grid" style="grid-template-columns: repeat(3, 1fr)">
        <div>
          <dt>Total</dt>
          <dd>{{ summary.total }}</dd>
        </div>
        <div>
          <dt>Successful</dt>
          <dd>{{ summary.successful }}</dd>
        </div>
        <div>
          <dt>Failed</dt>
          <dd>{{ summary.failed }}</dd>
        </div>
      </div>

      <template v-if="summary.errors.length">
        <h2>Errors</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Row</th>
                <th>Error</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="err in summary.errors" :key="err.index">
                <td>{{ err.index }}</td>
                <td style="white-space: normal">{{ err.error }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>

      <RouterLink v-if="summary.successful > 0" class="btn btn-primary" style="margin-top: 1rem" to="/">
        View imported tickets
      </RouterLink>
    </div>
  </div>
</template>
