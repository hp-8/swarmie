import { describe, it, expect } from 'vitest'
import { SWARMS } from '../lib/swarms.js'

describe('SWARMS catalogue', () => {
  it('has exactly 3 entries', () => {
    expect(SWARMS).toHaveLength(3)
  })

  it('each entry has required shape keys', () => {
    const requiredKeys = ['key', 'label', 'title', 'sub', 'placeholder']
    for (const swarm of SWARMS) {
      for (const k of requiredKeys) {
        expect(swarm, `${swarm.key} missing "${k}"`).toHaveProperty(k)
      }
    }
  })

  it('all swarms have agentNoun string', () => {
    for (const s of SWARMS) {
      expect(typeof s.agentNoun).toBe('string')
      expect(s.agentNoun.length).toBeGreaterThan(0)
    }
  })

  it('all swarms have enabled: true', () => {
    for (const s of SWARMS) {
      expect(s.enabled).toBe(true)
    }
  })
})
