import { describe, it, expect } from 'vitest'
import { pitchKind } from '../lib/pitchInput'

// Same cases as backend/tests/test_link_reader.py, so the two rules stay in step.
describe('pitchKind', () => {
  it.each([
    ['', 'empty'],
    ['just words', 'short'],
    ['https://acme.com', 'link'],
    ['acme.com/pricing', 'link'],
    ['www.acme.com', 'link'],
    ['Review my site: https://acme.com.', 'link'],
    ['https://claude.ai/share/abc', 'chat_link'],
    ['An invoicing tool for freelance designers that chases late payments, see https://acme.com', 'text'],
  ])('%s is %s', (text, kind) => expect(pitchKind(text)).toBe(kind))
})
