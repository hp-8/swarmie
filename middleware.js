// Vercel Routing Middleware: anonymous count of AI traffic, sent to Google Analytics.
//
// Two events:
//   ai_visit    a person arrived from an AI assistant (referrer or utm_source)
//   ai_crawler  an AI company's bot read a page
// Each carries the AI's name and the page, nothing else: no cookie, device id, IP or
// user agent, so it runs for every visit. Off until GA_API_SECRET is set in Vercel.

export const config = {
  matcher: ['/', '/new', '/roasts', '/mcp', '/signin', '/terms', '/privacy', '/llms.txt'],
}

const SITES = [
  [/(^|\.)(chatgpt\.com|chat\.openai\.com)$/, 'chatgpt'],
  [/(^|\.)claude\.ai$/, 'claude'],
  [/(^|\.)perplexity\.ai$/, 'perplexity'],
  [/^(gemini|bard)\.google\.com$/, 'gemini'],
  [/^copilot\.(microsoft|cloud\.microsoft)(\.com)?$/, 'copilot'],
  [/(^|\.)grok\.com$/, 'grok'],
  [/(^|\.)deepseek\.com$/, 'deepseek'],
  [/(^|\.)mistral\.ai$/, 'mistral'],
  [/(^|\.)meta\.ai$/, 'meta'],
  [/(^|\.)you\.com$/, 'you'],
  [/(^|\.)poe\.com$/, 'poe'],
]

// "-User" bots fetch a page because someone asked the assistant about it right then.
const BOTS = /ChatGPT-User|OAI-SearchBot|GPTBot|Claude-User|Claude-SearchBot|ClaudeBot|Perplexity-User|PerplexityBot|MistralAI-User|DuckAssistBot|meta-externalagent|Bytespider|CCBot|Amazonbot|Applebot/i

function siteName(host) {
  return SITES.find(([pattern]) => pattern.test(host))?.[1] || null
}

/** { name, params } for AI traffic, null for everything else. */
export function classify(url, headers) {
  const { pathname, searchParams, host } = new URL(url)
  const bot = (headers.get('user-agent') || '').match(BOTS)
  if (bot) return { name: 'ai_crawler', params: { ai_source: bot[0].toLowerCase(), landing_page: pathname } }

  let from = ''
  try { from = new URL(headers.get('referer')).host } catch { /* none, or not a URL */ }
  if (from === host) return null // moving around our own site
  const utm = (searchParams.get('utm_source') || '').toLowerCase()
  const source = siteName(from) || siteName(utm) || SITES.find(([, name]) => name === utm)?.[1]
  return source ? { name: 'ai_visit', params: { ai_source: source, landing_page: pathname } } : null
}

export default function middleware(request, context) {
  const secret = process.env.GA_API_SECRET
  const event = secret && request.method === 'GET' && classify(request.url, request.headers)
  if (!event) return
  const id = process.env.VITE_GA_ID || 'G-7X7E1L8EEL'
  context.waitUntil(
    fetch(`https://www.google-analytics.com/mp/collect?measurement_id=${id}&api_secret=${secret}`, {
      method: 'POST',
      // One fixed id for every event, so nobody is identifiable and user counts stay honest.
      body: JSON.stringify({ client_id: '1.1', non_personalized_ads: true, events: [event] }),
    }).catch(() => {}),
  )
}
