import { describe, it, expect, vi, beforeAll } from 'vitest'
import { mount } from '@vue/test-utils'
import RaiseView from '../components/swarm/RaiseView.vue'
import sample from '../data/sampleRaise.json'
import cases from '../../../backend/tests/raise_cases.json'
import { bestMove, run } from '../lib/raise'

beforeAll(() => {
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  Element.prototype.scrollIntoView = () => {}
})
const want = (w) => Number(w.findAll('.ol-stages b')[3].text())

describe('raise rules', () => {
  it.each(cases)('match the server at $amount, traction $traction', ({ amount, traction, result, best }) => {
    const { stops, ...mine } = run(sample, amount, traction)
    expect(mine).toEqual(result)
    expect(stops).toHaveLength(24)
    expect(bestMove(sample, amount, traction)).toEqual(best)
  })
})

describe('RaiseView', () => {
  it('delivers what the suggestion promised, and can go back', async () => {
    const w = mount(RaiseView, { props: { data: sample } })
    expect(want(w)).toBe(sample.today.want)
    await w.find('.move').trigger('click')
    expect(want(w)).toBe(sample.best.want)
    await w.find('.reset').trigger('click')
    expect(want(w)).toBe(sample.today.want)
  })

  it('links its figures and says what is only our judgement', () => {
    const w = mount(RaiseView, { props: { data: sample } })
    expect(w.findAll('dl a').every((a) => a.attributes('href').startsWith('https://'))).toBe(true)
    expect(w.text()).toContain('our judgement')
    expect(w.text()).toContain('not your chance of getting funded')
  })
})
