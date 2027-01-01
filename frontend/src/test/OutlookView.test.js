import { describe, it, expect, vi, beforeAll } from 'vitest'
import { mount } from '@vue/test-utils'
import OutlookView from '../components/swarm/OutlookView.vue'
import sample from '../data/sampleOutlook.json'

beforeAll(() => {
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  Element.prototype.scrollIntoView = () => {}
})
const buyers = (w) => Number(w.findAll('.ol-stages b')[3].text())

describe('OutlookView', () => {
  it('opens on today, naming the biggest reason people stop', () => {
    const w = mount(OutlookView, { props: { outlook: sample } })
    expect(w.find('.ol-title').text()).toBe('People want it. Few can buy it.')
    expect(buyers(w)).toBe(sample.today.buy)
    expect(w.findAll('.ol-why dl a').every((a) => a.attributes('href').startsWith('https://'))).toBe(true)
  })

  it('delivers what the suggested change promised, and can go back', async () => {
    const w = mount(OutlookView, { props: { outlook: sample } })
    await w.find('.move').trigger('click')
    expect(buyers(w)).toBe(sample.best_move.buy)
    await w.find('.reset').trigger('click')
    expect(buyers(w)).toBe(sample.today.buy)
  })

  it('hides the buyer choice when no organisation could pay', () => {
    const w = mount(OutlookView, { props: { outlook: { ...sample, org_label: '', org_price: 0 } } })
    expect(w.text()).not.toContain('Schools pay')
  })
})
