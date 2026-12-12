import { afterEach, describe, expect, it, vi } from 'vitest'
import { api } from './api'

function mockResponse({
  status,
  body = '',
  contentType = 'application/json',
}: {
  status: number
  body?: string
  contentType?: string
}) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: { get: () => contentType },
    text: vi.fn().mockResolvedValue(body),
    json: vi.fn(),
  }
}

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('campaign API response handling', () => {
  it('accepts an empty 204 delete response without trying to parse JSON', async () => {
    const response = mockResponse({ status: 204 })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response))

    await expect(api.campaigns.delete(42)).resolves.toBeNull()

    expect(response.text).toHaveBeenCalledOnce()
    expect(response.json).not.toHaveBeenCalled()
  })

  it('parses JSON campaign responses', async () => {
    const campaignList = { items: [], total: 0, page: 1, page_size: 20 }
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      mockResponse({ status: 200, body: JSON.stringify(campaignList) }),
    ))

    await expect(api.campaigns.list({ page: 1 })).resolves.toEqual(campaignList)
  })

  it('surfaces JSON HTTP errors from campaign deletion', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      mockResponse({
        status: 409,
        body: JSON.stringify({ detail: 'Approved drafts prevent deletion.' }),
      }),
    ))

    await expect(api.campaigns.delete(42)).rejects.toThrow(
      'Approved drafts prevent deletion.',
    )
  })

  it('rejects malformed or unexpected non-JSON success responses clearly', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      mockResponse({ status: 200, body: '{invalid' }),
    ))
    await expect(api.campaigns.list({})).rejects.toThrow('invalid JSON')

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(
      mockResponse({ status: 200, body: 'not JSON', contentType: 'text/plain' }),
    ))
    await expect(api.campaigns.list({})).rejects.toThrow('non-JSON response')
  })
})
