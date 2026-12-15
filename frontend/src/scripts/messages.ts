import { useMessagesStore } from '../stores/messages.store'
import type { SearchResult } from '@/models/ChatMessage'
import { API_URL } from './api'
import { searchDurationMs } from './metrics'

// Our own wording for the known statuses, clearer than the backend detail
const ERRORS_BY_STATUS: Record<number, string> = {
  503: 'Serveur Ollama injoignable (réseau IUT requis)',
  504: 'Le serveur Ollama met trop de temps à répondre, réessayer',
  500: "Index de recherche absent (lancer l'indexation)",
  422: 'Requête invalide',
}

// FastAPI puts the reason of an HTTPException in "detail" (a string). Its own validation
// errors (422) put a list there, and a proxy may answer HTML: both give null here.
async function readDetail(response: Response): Promise<string | null> {
  try {
    const body = await response.json()
    return typeof body.detail === 'string' ? body.detail : null
  } catch {
    return null
  }
}

async function errorMessage(response: Response): Promise<string> {
  const detail = await readDetail(response)
  return ERRORS_BY_STATUS[response.status] ?? detail ?? `Erreur du serveur (${response.status})`
}

// Unique ids even when two messages are added in the same millisecond
let lastId = Date.now()
function newId(): number {
  return ++lastId
}

function now(): string {
  return new Date().toLocaleTimeString()
}

export async function sendMessage(message: string): Promise<void> {
  const messagesStore = useMessagesStore()
  if (messagesStore.isLoading) return

  messagesStore.addMessage({ id: newId(), sender: '2', content: message, time: now() })
  messagesStore.isLoading = true

  try {
    const response = await fetch(`${API_URL}/requests/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query: message, k: 5 }),
    })

    if (!response.ok) {
      const error = await errorMessage(response)
      messagesStore.addMessage({ id: newId(), sender: '1', content: '', time: now(), error })
      return
    }

    const results: SearchResult[] = await response.json()
    const content = results.length ? `${results.length} image(s) trouvée(s)` : 'Aucune image trouvée'
    messagesStore.addMessage({ id: newId(), sender: '1', content, time: now(), results, searchMs: searchDurationMs(response) })
  } catch {
    // fetch only throws on network errors (backend down, CORS refused...)
    messagesStore.addMessage({ id: newId(), sender: '1', content: '', time: now(), error: 'API injoignable (backend lancé ?)' })
  } finally {
    messagesStore.isLoading = false
  }
}
