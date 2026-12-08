import { useMessagesStore } from '../stores/messages.store'
import type { SearchResult } from '@/models/ChatMessage'
import { API_URL } from './api'

const ERRORS_BY_STATUS: Record<number, string> = {
  503: 'Serveur Ollama injoignable (réseau IUT requis)',
  500: "Index de recherche absent (lancer l'indexation)",
  422: 'Requête invalide',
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
      const error = ERRORS_BY_STATUS[response.status] ?? `Erreur du serveur (${response.status})`
      messagesStore.addMessage({ id: newId(), sender: '1', content: '', time: now(), error })
      return
    }

    const results: SearchResult[] = await response.json()
    const content = results.length ? `${results.length} image(s) trouvée(s)` : 'Aucune image trouvée'
    messagesStore.addMessage({ id: newId(), sender: '1', content, time: now(), results })
  } catch {
    // fetch only throws on network errors (backend down, CORS refused...)
    messagesStore.addMessage({ id: newId(), sender: '1', content: '', time: now(), error: 'API injoignable (backend lancé ?)' })
  } finally {
    messagesStore.isLoading = false
  }
}
