export type FailedImage = {
  image: string
  reason: string
}

// Same contract as backend/models/IndexingStatus.py (GET and POST /indexing/)
export type IndexingStatus = {
  status: 'idle' | 'running' | 'done' | 'error'
  done: number
  total: number
  indexed: number
  skipped: number
  failed: FailedImage[]
  error: string | null
}