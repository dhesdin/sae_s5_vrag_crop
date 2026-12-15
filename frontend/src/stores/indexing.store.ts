import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import type { Alert } from '@/models/Alert'
import type { IndexingStatus } from '@/models/IndexingStatus'

export const useIndexingStore = defineStore('indexing', () => {
  // Last state received from the backend (null until the first answer)
  const state = ref<IndexingStatus | null>(null)
  // Message shown when a run ends, null when there is nothing to show
  const alert = ref<Alert | null>(null)

  const isRunning = computed(() => state.value?.status === 'running')
  // done / total as a percentage, for the width of the progress bar
  const percent = computed(() => {
    if (!state.value || state.value.total === 0) return 0
    return Math.round((100 * state.value.done) / state.value.total)
  })

  // Measures of the last image indexed in this run, null before the first one
  const lastMetrics = computed(() => state.value?.metrics.at(-1) ?? null)

  return { state, alert, isRunning, percent, lastMetrics }
})