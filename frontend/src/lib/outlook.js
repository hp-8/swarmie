// The crowd model behind the paths picture, run in the browser so the controls
// answer instantly. A line for line twin of backend/app/services/swarm/outlook.py;
// both are tested against src/data/sampleOutlook.json.

export const STAGES = ['notice', 'get', 'want', 'buy']
export const REASONS = ['get', 'want', 'price', 'buyer', 'proof']
const TRAITS = ['open', 'careful', 'proof', 'social', 'habit']
const STATED_PRICE_BIAS = 1.21 // people overstate what they'd pay by 21% (Schmidt & Bijmolt 2019)
const PROOF_LEVELS = [3, 6, 9]

function rng(seed) {
  let state = seed >>> 0
  return () => {
    state = (state + 0x6D2B79F5) >>> 0
    let t = Math.imul(state ^ (state >>> 15), state | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

export function crowd(types, n) {
  const total = types.reduce((a, t) => a + t.weight, 0)
  let index = 0
  let upto = types[0].weight
  return Array.from({ length: n }, (_, i) => {
    while (((i + 0.5) / n) * total > upto && index < types.length - 1) upto += types[++index].weight
    const draw = rng(1000 + i)
    const trait = draw() < 0.6 ? types[index].trait : TRAITS[Math.floor(draw() * 5)]
    return { type: index, trait, r: [draw(), draw(), draw(), draw()] }
  })
}

/** Where this person stops: one of REASONS, or '' if they would buy. */
export function outcome(o, person, levers) {
  const t = o.types[person.type]
  const { trait, r } = person
  const habit = t.habit + ({ open: -1.5, habit: 2 }[trait] || 0)
  let need = t.proof_need + ({ open: -1, careful: 1, proof: 2 }[trait] || 0)
  if (trait === 'social') need += levers.proof === 2 ? -1.5 : 1
  if (o.clarity + (r[0] - 0.5) * 4 < t.confusion) return 'get'
  if (t.pain + (r[1] - 0.5) * 4 < habit) return 'want'
  const org = levers.buyer === 'org'
  const budget = org ? t.org_budget : t.budget
  if ((org && budget <= 0) || (!org && t.needs_approval)) return 'buyer'
  const limit = (budget / STATED_PRICE_BIAS) * (0.7 + 0.6 * r[2]) * (trait === 'careful' ? 0.75 : 1)
  if (levers.price > limit) return 'price'
  if (PROOF_LEVELS[levers.proof] + (r[3] - 0.5) * 3 < need + (org ? 1 : 0)) return 'proof'
  return ''
}

export const today = (o) => ({ price: o.price, buyer: 'user', proof: o.proof })

export function run(o, people, levers) {
  const stops = people.map((p) => outcome(o, p, levers))
  const lost = Object.fromEntries(REASONS.map((k) => [k, stops.filter((s) => s === k).length]))
  const notice = people.length
  const get = notice - lost.get
  const worst = REASONS.reduce((a, k) => (lost[k] > lost[a] ? k : a), REASONS[0])
  return { notice, get, want: get - lost.want, buy: stops.filter((s) => !s).length, lost, worst, stops }
}

/** The single change that brings in the most buyers in this model, or null. */
export function bestMove(o, people, levers) {
  const base = run(o, people, levers).buy
  const options = []
  if (levers.buyer === 'user' && o.org_label && o.org_price > 0) options.push(['buyer', { ...levers, buyer: 'org', price: o.org_price }])
  if (levers.proof < 2) options.push(['proof', { ...levers, proof: levers.proof + 1 }])
  if (levers.price > 0) options.push(['price', { ...levers, price: Math.round(levers.price * 60) / 100 }])
  return options.reduce((best, [kind, change]) => {
    const { buy } = run(o, people, change)
    return buy > base && (!best || buy > best.buy) ? { kind, levers: change, buy } : best
  }, null)
}
