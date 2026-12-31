// Swarm catalogue: static config for the PitchInput workbench.
// Each swarm answers one founder decision and carries its own input voice
// (title, sub, placeholder). Pure data: no component state here.

export const SWARMS = [
  {
    key: 'validate',
    label: 'Validate',
    blurb: 'Will the market care?',
    enabled: true,
    agentNoun: 'agents',
    title: 'What should the panel review?',
    sub: 'The more specific you are, the more useful the answer.',
    placeholder: "Paste your website link, a ChatGPT or Claude chat, or a few sentences: what it is, who it's for and what it costs.",
  },
  {
    key: 'investor',
    tier: 'pack',
    label: 'Investor',
    blurb: 'Is it fundable?',
    enabled: true,
    agentNoun: 'investors',
    title: 'Which deck should the panel review?',
    sub: 'A panel of investor types reads it and tells you what they would ask, and why they would pass.',
    placeholder: "Paste your website link, a chat or your pitch: the problem, the market, your traction, the team and what you're raising. Or upload the deck below.",
  },
  {
    key: 'launch',
    tier: 'pack',
    label: 'Launch',
    blurb: 'Will the launch land?',
    enabled: true,
    agentNoun: 'commenters',
    title: 'Which launch should the panel review?',
    sub: 'A panel of Product Hunt, HN, Reddit and X regulars reacts before the real ones do.',
    placeholder: "Paste your website link, a chat or a few sentences: what you're launching, who it's for, where and why now.",
  },
]

// Investor + Launch are pack-only. The server enforces this (402 pack_required);
// the flag mirrors backend PAID_SWARMS_ENABLED for dev/demo builds.
export const PAID_UNLOCKED = import.meta.env.VITE_PAID_SWARMS_ENABLED === 'true'
// With billing on, pack-only types are bought with credits (server returns 401/402).
export const isLocked = (swarm) =>
  swarm?.tier === 'pack' && !PAID_UNLOCKED && import.meta.env.VITE_BILLING_ENABLED !== 'true'
