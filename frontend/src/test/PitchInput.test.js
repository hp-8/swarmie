import { describe, it, expect, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createRouter, createMemoryHistory } from 'vue-router'

// --- Module mocks (must be before component imports) ---
vi.mock('../api/roast.js', () => ({
  roastApi: {
    create: vi.fn().mockResolvedValue({ job_id: 'job_test_123' }),
    createDeck: vi.fn().mockResolvedValue({ job_id: 'job_test_456' }),
  },
}))

vi.mock('../lib/analytics.js', () => ({
  trackRoastStart: vi.fn().mockResolvedValue(undefined),
  trackParsedPitch: vi.fn().mockResolvedValue(undefined),
  trackReport: vi.fn().mockResolvedValue(undefined),
  trackReactions: vi.fn().mockResolvedValue(undefined),
  trackPdfDownload: vi.fn().mockResolvedValue(undefined),
  trackObjectionFeedback: vi.fn().mockResolvedValue(undefined),
}))

vi.mock('../lib/supabase.js', () => ({ supabase: null }))

// --- Helpers to build router ---
function makeRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'Home', component: { template: '<div />' } },
      { path: '/new', name: 'PitchInput', component: { template: '<div />' } },
      { path: '/run/:jobId', name: 'Watching', component: { template: '<div />' } },
      { path: '/terms', name: 'Terms', component: { template: '<div />' } },
      { path: '/privacy', name: 'Privacy', component: { template: '<div />' } },
    ],
  })
}

// Lazy import after mocks are registered
let PitchInput
beforeEach(async () => {
  PitchInput = (await import('../views/swarm/PitchInput.vue')).default
})

describe('PitchInput — panel size note', () => {
  it('never shows a price for the run', async () => {
    const router = makeRouter()
    await router.push('/new')
    const wrapper = mount(PitchInput, { global: { plugins: [router] } })
    for (const n of ['20', '500']) {
      await wrapper.findAll('.size-presets button').find((b) => b.text() === n).trigger('click')
      expect(wrapper.find('.field-size .field-meta').text()).not.toMatch(/\$/)
    }
  })
})

describe('PitchInput — canSubmit gating', () => {
  async function mountComp(router) {
    await router.push('/new')
    return mount(PitchInput, {
      global: { plugins: [router] },
    })
  }

  it('run button is disabled when pitch is empty (no consent)', async () => {
    const router = makeRouter()
    const wrapper = await mountComp(router)
    const btn = wrapper.find('button[type="submit"]')
    expect(btn.attributes('disabled')).toBeDefined()
  })

  it('run button remains disabled when pitch < 40 chars even with consent checked', async () => {
    const router = makeRouter()
    const wrapper = await mountComp(router)
    // Type a short pitch
    await wrapper.find('textarea').setValue('Short pitch')
    // Check the consent checkbox if it's visible
    const checkbox = wrapper.find('input[type="checkbox"]')
    if (checkbox.exists()) await checkbox.setValue(true)
    const btn = wrapper.find('button[type="submit"]')
    expect(btn.attributes('disabled')).toBeDefined()
  })

  it('run button is enabled when pitch >= 40 chars and consent is checked', async () => {
    const router = makeRouter()
    const wrapper = await mountComp(router)
    const longPitch = 'PROBLEM: We solve the enterprise data silo problem for mid-market SaaS companies.'
    await wrapper.find('textarea').setValue(longPitch)
    const checkbox = wrapper.find('input[type="checkbox"]')
    if (checkbox.exists()) await checkbox.setValue(true)
    const btn = wrapper.find('button[type="submit"]')
    expect(btn.attributes('disabled')).toBeUndefined()
  })
})

describe('PitchInput — runHint', () => {
  async function mountComp(router) {
    await router.push('/new')
    return mount(PitchInput, {
      global: { plugins: [router] },
    })
  }

  it('asks for something to review when empty', async () => {
    const router = makeRouter()
    const wrapper = await mountComp(router)
    expect(wrapper.find('.actions-hint').text()).toBe('paste something to review first')
  })

  it('asks for more detail when consent checked but pitch too short', async () => {
    const router = makeRouter()
    const wrapper = await mountComp(router)
    await wrapper.find('textarea').setValue('Short')
    const checkbox = wrapper.find('input[type="checkbox"]')
    if (checkbox.exists()) await checkbox.setValue(true)
    expect(wrapper.find('.actions-hint').text()).toBe('add a little more detail')
  })

  it('shows agent count hint when canSubmit is true', async () => {
    const router = makeRouter()
    const wrapper = await mountComp(router)
    const longPitch = 'PROBLEM: We solve the enterprise data silo problem for mid-market SaaS companies in 2024.'
    await wrapper.find('textarea').setValue(longPitch)
    const checkbox = wrapper.find('input[type="checkbox"]')
    if (checkbox.exists()) await checkbox.setValue(true)
    const hint = wrapper.find('.actions-hint').text()
    expect(hint).toContain('agents')
    expect(hint).toContain('60s')
  })
})

describe('PitchInput — links and chats', () => {
  async function submitDisabled(text) {
    const router = makeRouter()
    await router.push('/new')
    const wrapper = mount(PitchInput, { global: { plugins: [router] } })
    await wrapper.find('textarea').setValue(text)
    await wrapper.find('input[type="checkbox"]').setValue(true)
    return { wrapper, disabled: wrapper.find('button[type="submit"]').attributes('disabled') !== undefined }
  }

  it('accepts a bare website link', async () => {
    const { wrapper, disabled } = await submitDisabled('acme.com')
    expect(disabled).toBe(false)
    expect(wrapper.find('.input-note').text()).toContain('read the text on this page')
  })

  it('asks for the messages when given a chat link', async () => {
    const { wrapper, disabled } = await submitDisabled('https://chatgpt.com/share/abc-123')
    expect(disabled).toBe(true)
    expect(wrapper.find('.input-note').text()).toContain('Copy the messages')
  })
})

describe('PitchInput — pack-only review types', () => {
  it('locks Investor: shows the pack note and disables submit', async () => {
    const router = makeRouter()
    await router.push('/new')
    const wrapper = mount(PitchInput, { global: { plugins: [router] } })
    const investor = wrapper.findAll('.swarm-tab').find((b) => b.text().includes('Investor'))
    await investor.trigger('click')
    expect(wrapper.find('.pack-note').exists()).toBe(true)
    expect(wrapper.find('button[type="submit"]').attributes('disabled')).toBeDefined()
    expect(wrapper.find('.actions-hint').text()).toContain('Validate')
  })
})
