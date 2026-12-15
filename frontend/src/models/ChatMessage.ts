export type SearchResult = {
  rank: number
  image: string
  similarity: number
  matched: string
}

export type ChatMessage = {
  id: number
  sender: string
  content: string
  time: string
  results?: SearchResult[]
  searchMs?: number | null
  error?: string
}
