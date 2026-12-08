import { useGlobalVarStore } from "@/stores/globabVar.store"
import { storeToRefs } from "pinia"

import { sendMessage } from "@/scripts/messages"
import { useMessagesStore } from "@/stores/messages.store"

export function handleSearch(e: Event): void {
  e.preventDefault()

  const globalVarStore = useGlobalVarStore()
  const { isSearch, searchQuery, showConversation } = storeToRefs(globalVarStore)

  // Ignore empty queries and new searches while one is running
  if (!searchQuery.value.trim() || useMessagesStore().isLoading) return

  isSearch.value = true
  showConversation.value = true

  sendMessage(searchQuery.value)

  searchQuery.value = ''
}


