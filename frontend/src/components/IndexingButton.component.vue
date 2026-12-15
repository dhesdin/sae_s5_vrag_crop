<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { onMounted } from 'vue'
import AlertComponent from '@/components/AlertComponent.vue'
import { resumeIndexing, startIndexing } from '@/scripts/indexing'
import { formatImageMetrics } from '@/scripts/metrics' 
import { useIndexingStore } from '@/stores/indexing.store'

// long enough to read the counts and the mean metrics of the run
const ALERT_DURATION_MS = 10000
const indexingStore = useIndexingStore()
const { state, isRunning, percent, alert, lastMetrics } = storeToRefs(indexingStore)

// A run may already be in progress (page reloaded during indexing): show it and follow it
onMounted(resumeIndexing)

// AlertComponent emits "close" after ALERT_DURATION_MS or on its × button
function closeAlert(): void {
  indexingStore.alert = null
}
</script>

<template>
  <div class="indexing">
    <div class="indexing-row">
      <span v-if="isRunning && state" class="indexing-meta" aria-live="polite">
        <span class="status-dot"></span>{{ state.done }}/{{ state.total }} images
      </span>
      <button class="indexing-button" type="button" :disabled="isRunning" @click="startIndexing">
        {{ isRunning ? 'Indexation…' : 'Indexer' }}
      </button>
    </div>

    <div
      v-if="isRunning"
      class="progress"
      role="progressbar"
      :aria-valuenow="percent"
      aria-valuemin="0"
      aria-valuemax="100"
    >
      <div class="progress-fill" :style="{ width: `${percent}%` }"></div>
    </div>


    <span v-if="isRunning && lastMetrics" class="indexing-metrics">
      {{ lastMetrics.image }} : {{ formatImageMetrics(lastMetrics) }}
    </span>

    <AlertComponent v-if="alert" :message="alert" :duration-ms="ALERT_DURATION_MS" @close="closeAlert" />
  </div>
</template>

<style scoped lang="css">
.indexing {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.5rem;
}

.indexing-row {
  display: flex;
  align-items: center;
  gap: 0.9rem;
}

/* same look as .header-meta / .status-dot prepared in Header.component.vue */
.indexing-meta {
  display: flex;
  align-items: center;
  gap: 0.55rem;
  color: var(--color-ink-muted);
  font-size: 0.7rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--color-accent);
  animation: pulse 1.4s ease-in-out infinite;
}

/* same look as .search-button */
.indexing-button {
  height: 36px;
  padding: 0 14px;
  border: none;
  border-radius: 9px;
  background: var(--color-ink);
  color: white;
  cursor: pointer;
  font-family: inherit;
  font-size: 0.78rem;
  font-weight: 700;
  transition: background 0.2s ease, transform 0.2s ease;
}

.indexing-button:hover:not(:disabled) {
  background: var(--color-violet);
  transform: translateY(-1px);
}

.indexing-button:focus-visible {
  outline: 3px solid rgba(113, 56, 214, 0.35);
  outline-offset: 2px;
}

.indexing-button:disabled {
  cursor: progress;
  opacity: 0.55;
}

/* same gradient as .popup-glow in AlertComponent.vue */
.progress {
  width: 180px;
  height: 3px;
  border-radius: 3px;
  background: rgba(24, 24, 24, 0.1);
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--color-violet), var(--color-accent));
  transition: width 0.6s ease;
}

.indexing-metrics {
  color: var(--color-ink-muted);
  font-size: 0.7rem;
}

@keyframes pulse {
  50% {
    opacity: 0.3;
  }
}

@media (max-width: 560px) {
  .indexing-meta { display: none; }
  .progress { width: 120px; }
}
</style>