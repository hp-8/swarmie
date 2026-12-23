import { describe, it, expect, vi, afterEach } from 'vitest'
import middleware, { classify } from '../../../middleware.js'

const SITE = 'https://swarmie.harshpatadia.com'
const from = (url, headers = {}) => classify(url, new Headers(headers))

describe('classify', () => {
  it.each([
    [`${SITE}/`, { referer: 'https://chatgpt.com/' }, 'ai_visit', 'chatgpt', '/'],
    [`${SITE}/mcp?utm_source=chatgpt.com`, {}, 'ai_visit', 'chatgpt', '/mcp'],
    [`${SITE}/?utm_source=perplexity`, {}, 'ai_visit', 'perplexity', '/'],
    [`${SITE}/new`, { referer: 'https://claude.ai/chat/1' }, 'ai_visit', 'claude', '/new'],
    [`${SITE}/`, { referer: 'https://copilot.microsoft.com/' }, 'ai_visit', 'copilot', '/'],
    [`${SITE}/llms.txt`, { 'user-agent': 'Mozilla/5.0; compatible; GPTBot/1.2' }, 'ai_crawler', 'gptbot', '/llms.txt'],
  ])('%s %o', (url, headers, name, ai_source, landing_page) => {
    expect(from(url, headers)).toEqual({ name, params: { ai_source, landing_page } })
  })

  it.each([
    [`${SITE}/`, {}],
    [`${SITE}/`, { referer: 'https://www.google.com/' }],
    [`${SITE}/`, { referer: 'https://notclaude.ai/' }],
    [`${SITE}/?utm_source=newsletter`, { referer: 'garbage' }],
    [`${SITE}/new?utm_source=chatgpt.com`, { referer: `${SITE}/` }],
  ])('ignores %s %o', (url, headers) => expect(from(url, headers)).toBeNull())
})

describe('middleware', () => {
  afterEach(() => { vi.unstubAllGlobals(); vi.unstubAllEnvs() })
  // jsdom drops the referer header from Request, so use a plain stand-in.
  const request = { method: 'GET', url: `${SITE}/`, headers: new Headers({ referer: 'https://claude.ai/' }) }

  it('does nothing without the secret', () => {
    vi.stubEnv('GA_API_SECRET', '')
    const waitUntil = vi.fn()
    middleware(request, { waitUntil })
    expect(waitUntil).not.toHaveBeenCalled()
  })

  it('sends only the source and page, and lets the request through', () => {
    vi.stubEnv('GA_API_SECRET', 's')
    const fetch = vi.fn().mockResolvedValue({})
    vi.stubGlobal('fetch', fetch)
    expect(middleware(request, { waitUntil: vi.fn() })).toBeUndefined()
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({
      client_id: '1.1', non_personalized_ads: true,
      events: [{ name: 'ai_visit', params: { ai_source: 'claude', landing_page: '/' } }],
    })
  })
})
