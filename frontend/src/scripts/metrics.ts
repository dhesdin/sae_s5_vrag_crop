import type { ImageMetrics } from '@/models/IndexingStatus'

// "search;dur=412.3" (Server-Timing header, in ms) -> 412.3, null when the header is missing
export function searchDurationMs(response: Response): number | null {
  const match = response.headers.get('Server-Timing')?.match(/dur=([\d.]+)/)
  return match ? Number(match[1]) : null
}

// "57.8 s · 20.0 tokens/s", a measure Ollama did not send (null) is left out
function formatMeasures(durationS: number | null, tokensPerSecond: number | null): string {
  const parts: string[] = []
  if (durationS !== null) parts.push(`${durationS.toFixed(1)} s`)
  if (tokensPerSecond !== null) parts.push(`${tokensPerSecond.toFixed(1)} tokens/s`)
  return parts.join(' · ')
}

// Mean of the known values, null when there is none
function mean(values: (number | null)[]): number | null {
  const known = values.filter((v): v is number => v !== null)
  return known.length ? known.reduce((sum, v) => sum + v, 0) / known.length : null
}

export function formatImageMetrics(metrics: ImageMetrics): string {
  return formatMeasures(metrics.duration_s, metrics.tokens_per_second)
}

// Mean over the images indexed in this run, '' when there is nothing to show
export function formatMeanMetrics(metrics: ImageMetrics[]): string {
  return formatMeasures(
    mean(metrics.map((m) => m.duration_s)),
    mean(metrics.map((m) => m.tokens_per_second)),
  )
}