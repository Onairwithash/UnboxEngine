import type { ResearchResponse, StreamEvent } from '../types';

export const API_URL = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '');

export class ApiError extends Error {
  constructor(
    message: string,
    public status?: number,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function errorFrom(response: Response): Promise<ApiError> {
  let detail = `Request failed with status ${response.status}`;
  try {
    const body = await response.json();
    if (typeof body?.detail === 'string') detail = body.detail;
  } catch {
    /* non-JSON error body */
  }
  return new ApiError(detail, response.status);
}

/** Plain request/response call to POST /research. */
export async function research(query: string, signal?: AbortSignal): Promise<ResearchResponse> {
  const response = await fetch(`${API_URL}/research`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
    signal,
  });
  if (!response.ok) throw await errorFrom(response);
  return response.json();
}

/**
 * Streaming call to POST /research/stream (NDJSON).
 * `onEvent` receives every progress event; the promise resolves with the final result.
 */
export async function researchStream(
  query: string,
  onEvent: (event: StreamEvent) => void,
  signal?: AbortSignal,
): Promise<ResearchResponse> {
  const response = await fetch(`${API_URL}/research/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
    signal,
  });
  if (!response.ok) throw await errorFrom(response);
  if (!response.body) return research(query, signal);

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  for (;;) {
    const { done, value } = await reader.read();
    if (value) buffer += decoder.decode(value, { stream: !done });
    const lines = buffer.split('\n');
    buffer = done ? '' : (lines.pop() ?? '');

    for (const line of lines) {
      if (!line.trim()) continue;
      const event = JSON.parse(line) as StreamEvent;
      onEvent(event);
      if (event.type === 'result') return event.data;
      if (event.type === 'error') throw new ApiError(event.message, event.status);
    }
    if (done) break;
  }
  throw new ApiError('The research stream ended without a result.');
}
