import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { ChatMessage } from '@/models/ChatMessage'

export const useMessagesStore = defineStore('messages', () => {
  const messages = ref<ChatMessage[]>([])
  // True while a search request is running, to show a loader and block double sends
  const isLoading = ref<boolean>(false)

  const addMessage = (message: ChatMessage) => {
    messages.value.push(message)
  }

  return { messages, isLoading, addMessage }
})
