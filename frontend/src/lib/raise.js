// Which kinds of investor stay in. Twin of backend/app/services/swarm/raise_view.py;
// both are tested against src/data/sampleRaise.json.
export const AMOUNTS = [100, 250, 500, 750, 1000, 1500, 2000, 3000, 4000, 5000] // $k
export const REASONS = ['fit', 'small', 'big', 'traction', 'team', 'market', 'edge']

export function stop(v, kind, amount, traction) {
  if (!kind.fit) return 'fit'
  if (amount < kind.lo) return 'small'
  if (amount > kind.hi) return 'big'
  if (traction < kind.traction) return 'traction'
  return v.scores[kind.cares] < kind.bar ? kind.cares : ''
}

export function run(v, amount, traction) {
  const stops = v.kinds.map((k) => stop(v, k, amount, traction))
  const lost = Object.fromEntries(REASONS.map((r) => [r, stops.filter((s) => s === r).length]))
  const meet = stops.length - lost.fit - lost.small - lost.big
  return { open: stops.length, meet, look: meet - lost.traction, want: stops.filter((s) => !s).length, lost, stops }
}

/** The pitch with one thing improved: what a good month's work might change. */
export const improve = (v, traction, what) => (what === 'traction'
  ? { v, traction: Math.min(3, traction + 1) }
  : { v: { ...v, scores: { ...v.scores, [what]: Math.min(10, v.scores[what] + 2) } }, traction })

export function bestMove(v, amount, traction) {
  const base = run(v, amount, traction).want
  return ['traction', 'team', 'market', 'edge'].reduce((best, what) => {
    const next = improve(v, traction, what)
    const { want } = run(next.v, amount, next.traction)
    return want > (best ? best.want : base) ? { what, want } : best
  }, null)
}
