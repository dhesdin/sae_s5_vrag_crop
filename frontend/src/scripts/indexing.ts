import type { Alert } from '@/models/Alert'
import type { IndexingStatus } from '@/models/IndexingStatus'
import { useIndexingStore } from '@/stores/indexing.store'
import { API_URL } from './api'
import { formatMeanMetrics } from './metrics'

// One image takes ~45 s with the IUT model: asking every 2 s is more than enough
const POLL_INTERVAL_MS = 2000

let pollTimer: number | null = null

// Message of the alert shown when a run ends ("done" or "error")
function endMessage(state: IndexingStatus): Alert {
  if (state.status === 'error') {
    return { title: 'Indexation interrompue', content: state.error ?? 'Erreur inconnue' }
  }

  const plural = (n: number) => (n > 1 ? 's' : '')
  const parts = [`${state.indexed} image${plural(state.indexed)} indexée${plural(state.indexed)}`]
  if (state.skipped > 0) parts.push(`${state.skipped} déjà présente${plural(state.skipped)}`)
  if (state.failed.length > 0) parts.push(`${state.failed.length} en échec`)

  const mean = formatMeanMetrics(state.metrics)
  if (mean) parts.push(`moyenne ${mean} par image`)

  return { title: 'Indexation terminée', content: parts.join(', ') }
}

async function fetchStatus(): Promise<IndexingStatus> {
  const response = await fetch(`${API_URL}/indexing/`)
  if (!response.ok) throw new Error(`Erreur du serveur (${response.status})`)
  return await response.json()
}

function stopPolling(): void {
  if (pollTimer !== null) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

// Called every POLL_INTERVAL_MS while a run is in progress
async function poll(): Promise<void> {
  const store = useIndexingStore()
  let state: IndexingStatus
  try {
    state = await fetchStatus()
  } catch {
    stopPolling()
    store.alert = { title: 'Indexation', content: 'API injoignable (backend lancé ?)' }
    return
  }
  store.state = state
  if (state.status !== 'running') {
    stopPolling()
    store.alert = endMessage(state)
  }
}

function startPolling(): void {
  if (pollTimer === null) pollTimer = window.setInterval(poll, POLL_INTERVAL_MS)
}

// Button click: POST /indexing/, then follow the progress
export async function startIndexing(): Promise<void> {
  const store = useIndexingStore()
  if (store.isRunning) return

  try {
    const response = await fetch(`${API_URL}/indexing/`, { method: 'POST' })
    const body = await response.json()

    if (response.status === 409) {
      // already running (started from another tab): just follow it
      startPolling()
      return
    }
    if (!response.ok) {
      store.alert = { title: 'Indexation impossible', content: body.detail ?? `Erreur du serveur (${response.status})` }
      return
    }
    store.state = body
    startPolling()
  } catch {
    store.alert = { title: 'Indexation impossible', content: 'API injoignable (backend lancé ?)' }
  }
}

// Page load: if a run is already in progress (page reloaded), show it and follow it
export async function resumeIndexing(): Promise<void> {
  const store = useIndexingStore()
  try {
    store.state = await fetchStatus()
  } catch {
    return // backend down: the button click will report it
  }
  if (store.state.status === 'running') startPolling()
}