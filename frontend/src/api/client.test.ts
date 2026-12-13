import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, searchPlaces } from './client'

function respond(status: number, body: unknown) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status })))
}

afterEach(() => vi.unstubAllGlobals())

describe('API errors', () => {
  it('uses the message and code sent by the server', async () => {
    respond(429, { error: 'Try again shortly.', code: 'search_rate_limited' })
    await expect(searchPlaces('denver')).rejects.toMatchObject({
      message: 'Try again shortly.',
      code: 'search_rate_limited',
      status: 429,
    })
  })

  it('turns field validation errors into one sentence', async () => {
    respond(400, { load_lbs: ['Too heavy.'] })
    await expect(searchPlaces('denver')).rejects.toThrow('load lbs: Too heavy.')
  })

  it('explains a network failure', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('offline')))
    await expect(searchPlaces('denver')).rejects.toBeInstanceOf(ApiError)
  })
})
