// The Swarmie mark: three threads draw an S. Two carry on, the inner one stops.
// One definition for the site, the share card and the PDF. The files in /public
// (favicon.svg, logo.svg, icon.png, apple-touch-icon.png) are made from it by
// scripts/logo.mjs.
export const LOGO_COLORS = { go: '#0b5b55', stop: '#d6573a' }
export const LOGO_SIZE = 64

// offset: distance from the middle thread. cut: ends after the first bend.
export const THREADS = [
  { offset: 6, color: 'go', cut: false },
  { offset: 0, color: 'go', cut: false },
  { offset: -6, color: 'stop', cut: true },
]
export const THREAD_WIDTH = 4

// At browser tab size three threads blur together, so the small mark has two heavier ones.
export const SMALL_THREADS = [
  { offset: 3, color: 'go', cut: false },
  { offset: -6, color: 'stop', cut: true },
]
export const SMALL_WIDTH = 6.5

/** SVG path data for one thread, in a 64 by 64 box. */
export function threadPath({ offset: d, cut }) {
  const top = `M51 ${12 - d}H32A${10 + d} ${10 + d} 0 0 0 32 ${32 + d}`
  return cut ? top : `${top}A${10 - d} ${10 - d} 0 0 1 32 ${52 - d}H13`
}

/** The same thread as points, for drawing tools without arcs (the PDF). */
export function threadPoints({ offset: d, cut }, steps = 24) {
  const bend = (cy, r, side) => Array.from({ length: steps + 1 }, (_, i) => {
    const a = (Math.PI * i) / steps
    return [32 + side * r * Math.sin(a), cy - r * Math.cos(a)]
  })
  const top = [[51, 12 - d], ...bend(22, 10 + d, -1)]
  return cut ? top : [...top, ...bend(42, 10 - d, 1), [13, 52 - d]]
}
