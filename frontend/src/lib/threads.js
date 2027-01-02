// Draws the threads: one line per person, left to right through four stages.
// Used by every outlook, so the picture behaves the same everywhere.
const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches
const noise = (i) => { const x = Math.sin(i * 78.2 + 2) * 43758.5; return x - Math.floor(x) }

/**
 * n: number of <path> elements already inside the svg.
 * draw(state, animate): state.at[i] is the stage (1 to 3) where thread i stops, 0 if it
 * never does; state.counts are the people left at each stage; state.cls[i] is its class.
 */
export function createThreads(svg, n) {
  const spread = Array.from({ length: n }, (_, i) => noise(i))
  // Neighbours in the data are alike; shuffle so losses thin the whole band.
  const row = [...Array(n).keys()].sort((a, b) => spread[a] - spread[b]).reduce((m, t, i) => { m[t] = i; return m }, [])
  let shown = null
  let frame = 0

  function target({ at, counts }, w, h) {
    const X = [0, 1, 2, 3].map((i) => (w * (i + 0.5)) / 4)
    const mid = h * 0.42
    const gap = (h * 0.76) / n
    const width = counts.map((c) => (c / counts[0]) * 0.86 + 0.14)
    return at.map((stage, t) => {
      const y = width.map((k) => mid + (row[t] - n / 2) * gap * k)
      const pts = [y[0]]
      let end = null
      for (let s = 1; s < 4; s++) {
        if (end) { pts.push(...end, ...end, ...end); continue }
        const [x0, x1, m] = [X[s - 1], X[s], (X[s] - X[s - 1]) / 2]
        if (stage === s) {
          const ex = x0 + (x1 - x0) * (0.5 + spread[t] * 0.35)
          end = [ex, h * (0.88 + ((spread[t] * 7) % 1) * 0.11)]
          pts.push(x0 + m * 0.8, y[s - 1], ex - m * 0.35, end[1], ...end)
        } else pts.push(x0 + m, y[s - 1], x1 - m, y[s], x1, y[s])
      }
      return [...pts, ...(end || [w, y[3]])]
    })
  }

  function paint(all) {
    const x0 = svg.clientWidth / 8
    all.forEach((p, t) => {
      const [y, ...c] = p.map((v) => Math.round(v * 10) / 10)
      svg.children[t].setAttribute('d', `M0 ${y}L${x0} ${y}C${c.slice(0, 6)}C${c.slice(6, 12)}C${c.slice(12, 18)}L${c.slice(18)}`)
    })
  }

  return {
    draw(state, animate) {
      state.cls.forEach((c, t) => svg.children[t].setAttribute('class', c))
      if (!svg.clientWidth) return
      cancelAnimationFrame(frame)
      const to = target(state, svg.clientWidth, svg.clientHeight)
      const from = shown
      if (!animate || !from || reduced()) { shown = to; paint(to); return }
      const start = performance.now()
      const tick = (now) => {
        const u = Math.min(1, (now - start) / 700)
        const e = 1 - (1 - u) ** 3
        shown = to.map((p, i) => p.map((v, j) => from[i][j] + (v - from[i][j]) * e))
        paint(shown)
        if (u < 1) frame = requestAnimationFrame(tick)
      }
      frame = requestAnimationFrame(tick)
    },
    /** Index of the thread nearest a pointer event. */
    nearest(event) {
      const box = svg.getBoundingClientRect()
      const [px, py] = [event.clientX - box.left, event.clientY - box.top]
      let best = [Infinity, 0]
      for (let i = 0; i < n; i++) {
        const path = svg.children[i]
        const length = path.getTotalLength()
        for (let k = 0; k <= 40; k++) {
          const q = path.getPointAtLength((length * k) / 40)
          const d = (q.x - px) ** 2 + (q.y - py) ** 2
          if (d < best[0]) best = [d, i]
        }
      }
      return best[1]
    },
    stop() { cancelAnimationFrame(frame) },
  }
}
