import type { PlayerCandidate } from '../types/api'

export class ApiError extends Error {
  status: number
  /** Only when a player name was ambiguous (status 409). */
  candidates: PlayerCandidate[]

  constructor(status: number, message: string, candidates: PlayerCandidate[] = []) {
    super(message)
    this.status = status
    this.candidates = candidates
  }
}

type ParamValue = string | number | boolean | string[] | null | undefined

/** GET request to the backend. Empty parameters are left out. Throws ApiError with the message of the API. */
export async function apiGet<T>(path: string, params: Record<string, ParamValue> = {}): Promise<T> {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue
    if (Array.isArray(value)) value.forEach((item) => query.append(key, item))
    else query.append(key, String(value))
  }
  const queryString = query.toString()
  return handle<T>(await fetch(queryString ? `${path}?${queryString}` : path))
}

/** POST request with a JSON body. */
export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  return handle<T>(
    await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  )
}

async function handle<T>(response: Response): Promise<T> {
  if (response.ok) return (await response.json()) as T

  let message = `Request failed (${response.status})`
  let candidates: PlayerCandidate[] = []
  try {
    const body = await response.json()
    if (typeof body.detail === 'string') message = body.detail
    if (Array.isArray(body.candidates)) candidates = body.candidates
  } catch {
    // the body was not JSON
  }
  throw new ApiError(response.status, message, candidates)
}
