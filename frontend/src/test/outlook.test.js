import { describe, it, expect } from 'vitest'
import sample from '../data/sampleOutlook.json'
import library from '../data/library.json'
import cases from '../../../backend/tests/outlook_cases.json'
import { REASONS, bestMove, crowd, run, today } from '../lib/outlook'

describe('outlook model', () => {
  it.each(cases)('matches the server for $n people, $levers', ({ n, levers, result }) => {
    const { stops, ...mine } = run(sample, crowd(sample.types, n), levers)
    expect(mine).toEqual(result)
    expect(stops).toHaveLength(n)
  })

  it('agrees with the server on the best move', () => {
    expect(bestMove(sample, crowd(sample.types, 100), today(sample))).toEqual(sample.best_move)
  })

  it('never gains buyers from a higher price', () => {
    const people = crowd(sample.types, 500)
    const buys = [0, 5, 9, 20, 60].map((price) => run(sample, people, { ...today(sample), price }).buy)
    expect(buys).toEqual([...buys].sort((a, b) => b - a))
  })
})

describe('evidence library', () => {
  it('covers every reason with a behaviour, a company that stopped and one that solved it', () => {
    for (const reason of REASONS) {
      expect(library.behaviours.some((b) => b.reason === reason)).toBe(true)
      expect(library.cases.filter((c) => c.reason === reason).map((c) => c.outcome).sort()).toEqual(['solved', 'stopped'])
    }
  })

  it('gives every entry a source link, and every behaviour a strength', () => {
    for (const e of [...library.behaviours, ...library.cases]) {
      expect(e.source).toBeTruthy()
      expect(new URL(e.url).protocol).toBe('https:')
    }
    for (const b of library.behaviours) expect(['strong', 'fair', 'mixed']).toContain(b.strength)
  })
})
