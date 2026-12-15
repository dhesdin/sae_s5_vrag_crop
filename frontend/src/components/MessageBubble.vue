<template>
  <div class="message-container" :class="{ 'is-assistant': response.sender == '1', 'has-results': response.results?.length }">
    <span class="sender">{{ response.sender == '1' ? 'Aspect' : 'Vous' }}</span>
    <p v-if="response.error" class="content error">{{ response.error }}</p>
    <p v-else-if="response.content" class="content">{{ response.content }}</p>
    <ol v-if="response.results?.length" class="results">
      <li v-for="r in response.results" :key="r.image" class="result">
        <span class="rank">#{{ r.rank }}</span>
        <img :src="`${API_URL}/dataset/${r.image}`" :alt="r.matched" loading="lazy" />
        <div class="result-info">
            <span class="score" title="Similarité cosinus brute (de -1 à 1)">Score : {{ r.similarity.toFixed(2) }}</span>
          <span class="matched">{{ r.matched }}</span>
        </div>
      </li>
    </ol>
    <span v-if="response.searchMs != null" class="metrics">Recherche en {{ (response.searchMs / 1000).toFixed(2) }} s</span>
    <span class="date">{{ response.time }}</span>
  </div>
</template>

<script setup lang="ts">
import type { ChatMessage } from '@/models/ChatMessage';
import { API_URL } from '@/scripts/api';

defineProps<{
  response: ChatMessage
}>()
</script>

<style scoped>
.results {
  display: flex;
  flex-direction: column;
  gap: .6rem;
  margin: .2rem 0 0;
  padding: 0;
  list-style: none;
}

.result {
  display: flex;
  align-items: center;
  gap: .75rem;
}

.result img {
  width: 96px;
  height: 72px;
  flex: 0 0 auto;
  object-fit: cover;
  border-radius: 8px;
  background: rgba(24, 24, 24, .06);
}

.rank {
  min-width: 2rem;
  color: var(--color-violet);
  font-size: .9rem;
  font-weight: 700;
}

.result-info {
  display: flex;
  flex-direction: column;
  gap: .2rem;
  min-width: 0;
}

.score {
  font-size: .8rem;
  font-weight: 700;
}

.matched {
  color: var(--color-ink-muted);
  font-size: .8rem;
  overflow-wrap: break-word;
}

.metrics {
  color: var(--color-ink-muted);
  font-size: 0.7rem;
}

.error { color: #b42318; }

.message-container.has-results { width: 100%; max-width: 100%; }

.message-container {
  display: flex;
  flex-direction: column;
  gap: .4rem;
  position: relative;
  width: fit-content;
  max-width: min(78%, 520px);
  margin: 1rem 0 1rem auto;
  padding: .85rem 1rem .7rem;
  border: 1px solid rgba(24, 24, 24, .08);
  border-radius: 14px 14px 4px 14px;
  background: var(--color-ink);
  color: white;
  box-sizing: border-box;
  animation: slideUpFade .25s ease-out both;
}

.content {
  font-size: .9rem;
  line-height: 1.5;
  margin: 0;
  overflow-wrap: break-word;
}

.sender {
  color: var(--color-accent);
  font-size: .68rem;
  font-weight: 700;
  letter-spacing: .04em;
}

.date {
  align-self: flex-end;
  color: rgba(255, 255, 255, .62);
  font-size: .65rem;
}

.message-container.is-assistant {
  margin-right: auto;
  margin-left: 0;
  border-color: rgba(113, 56, 214, .14);
  border-radius: 14px 14px 14px 4px;
  background: white;
  color: var(--color-ink);
}

.message-container.is-assistant .sender { color: var(--color-violet); }
.message-container.is-assistant .date { color: var(--color-ink-muted); }

@keyframes slideUpFade {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

@media (max-width: 560px) {
  .message-container { max-width: 90%; }
}
</style>
