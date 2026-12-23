// What someone put in the pitch box. Mirrors the server's rules (find_link and
// MIN_PITCH_WORDS) so the button only lights up for something the panel can read.
export const MAX_PITCH_CHARS = 60000
const MIN_WORDS = 8
const URLS = /(?:https?:\/\/|www\.)\S+/gi
const BARE_DOMAIN = /^(?:[a-z0-9-]+\.)+[a-z]{2,}(?:\/\S*)?$/i
const CHAT_LINK = /^(?:https?:\/\/)?(?:www\.)?(?:chatgpt\.com|chat\.openai\.com|claude\.ai|gemini\.google\.com|g\.co|perplexity\.ai|grok\.com)(?:\/|$)/i

const words = (s) => (s.match(/[A-Za-z]{2,}/g) || []).length

/** 'empty' | 'short' | 'link' | 'chat_link' | 'text' */
export function pitchKind(text) {
  const t = text.trim()
  if (!t) return 'empty'
  const urls = BARE_DOMAIN.test(t) ? [t] : t.match(URLS) || []
  if (urls.length === 1 && words(t.replace(urls[0], ' ')) < MIN_WORDS) {
    return CHAT_LINK.test(urls[0]) ? 'chat_link' : 'link'
  }
  return words(t) >= MIN_WORDS ? 'text' : 'short'
}
