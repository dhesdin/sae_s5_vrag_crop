export type FailedImage = {
  image: string
  reason: string
}

// VLM measures of one indexed image, null when Ollama did not send them
export type ImageMetrics = {
  image: string
  duration_s: number | null
  generated_tokens: number | null
  tokens_per_second: number | null
}

// Same contract as backend/models/IndexingStatus.py (GET and POST /indexing/)
export type IndexingStatus = {
  status: 'idle' | 'running' | 'done' | 'error'
  done: number
  total: number
  indexed: number
  skipped: number
  failed: FailedImage[]
  metrics: ImageMetrics[]
  error: string | null
}