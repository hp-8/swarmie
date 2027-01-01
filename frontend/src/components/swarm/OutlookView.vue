<template>
  <section class="ol" :aria-label="`Outlook for ${subject || 'this idea'}`">
    <p v-if="subject" class="ol-subject">{{ subject }}</p>
    <component :is="tag" class="ol-title" aria-live="polite">{{ headline }}</component>

    <div class="ol-controls" role="group" aria-label="Try a different path">
      <div v-if="o.org_label" class="seg" role="group" aria-label="Who pays">
        <button v-for="b in BUYERS" :key="b.key" type="button" :aria-pressed="levers.buyer === b.key" @click="setBuyer(b.key)">{{ b.label }}</button>
      </div>
      <label class="price">
        <span>Price <b>{{ money(levers.price) }}</b> a month</span>
        <input type="range" min="0" max="100" :value="slider" :aria-valuetext="`${money(levers.price)} a month`" @input="setPrice($event.target.value)">
      </label>
      <div class="seg" role="group" aria-label="Proof you can show">
        <button v-for="(label, i) in PROOF" :key="label" type="button" :aria-pressed="levers.proof === i" @click="levers = { ...levers, proof: i }">{{ label }}</button>
      </div>
      <button v-if="changed" type="button" class="reset" @click="reset">Back to today</button>
    </div>

    <svg ref="svg" class="ol-fig" role="img" :aria-label="summary"><path v-for="i in threads.length" :key="i" /></svg>

    <div class="ol-stages">
      <button
        v-for="s in STAGE_LABELS" :key="s.key" type="button"
        :class="{ hot: s.key === worstStage }" :aria-pressed="stage === s.key" @click="picked = s.key"
      ><b>{{ result[s.key] }}</b>{{ s.label }}</button>
    </div>

    <div class="ol-why" aria-live="polite">
      <div>
        <h3>{{ why.title }}</h3>
        <p v-if="behaviour" class="do">{{ behaviour.do }}</p>
      </div>
      <button v-if="move" type="button" class="move" @click="takeMove">
        {{ moveLabel }}<span>{{ move.buy }} would buy, not {{ result.buy }}</span>
      </button>
    </div>

    <details class="ol-more">
      <summary>Why, and who’s been here before</summary>
      <blockquote v-if="speaker">“{{ speaker.says }}”<cite>AI reviewer, {{ speaker.role }}</cite></blockquote>
      <dl v-if="behaviour">
        <div>
          <dt>{{ behaviour.name }}</dt>
          <dd>{{ behaviour.says }} <a :href="behaviour.url" target="_blank" rel="noopener">{{ behaviour.source }}</a> <i>{{ STRENGTH[behaviour.strength] }}</i></dd>
        </div>
        <div v-for="c in cases" :key="c.id">
          <dt>{{ c.name }}, {{ c.year }} <i>{{ c.outcome === 'solved' ? 'got past it' : 'stopped here' }}</i></dt>
          <dd>{{ c.line }} <a :href="c.url" target="_blank" rel="noopener">{{ c.source }}</a></dd>
        </div>
      </dl>
      <p class="ol-note">
        AI described {{ o.types.length }} kinds of people, and we modelled them as {{ o.people }}.
        <template v-if="o.check">We asked {{ o.check.asked }} of them directly, and {{ o.check.agreed }} matched this picture.</template>
        People overstate what they’d pay, so we correct for it. Cases are examples, not proof.
      </p>
    </details>
    <p class="ol-note">
      {{ o.sample ? 'Sample numbers. ' : '' }}Modelled by AI. Not a forecast.{{ o.price_known ? '' : ' Your pitch had no price, so we estimated one.' }}
    </p>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import library from '../../data/library.json'
import { bestMove, crowd, run, today } from '../../lib/outlook'
import { track } from '../../lib/thirdParty'

const props = defineProps({
  outlook: { type: Object, required: true },
  subject: { type: String, default: '' },
  tag: { type: String, default: 'h1' },
})
const o = props.outlook

const STAGE_LABELS = [{ key: 'notice', label: 'See it' }, { key: 'get', label: 'Get it' }, { key: 'want', label: 'Want it' }, { key: 'buy', label: 'Would buy' }]
const PROOF = ['No proof', 'Early users', 'Proven results']
const STRENGTH = { strong: 'Strong evidence', fair: 'Fair evidence', mixed: 'Mixed evidence' }
const BUYERS = [{ key: 'user', label: `${o.user_label} pay` }, { key: 'org', label: `${o.org_label} pay` }]

const people = crowd(o.types, o.people)
const levers = ref(today(o))
const picked = ref('')
const result = computed(() => run(o, people, levers.value))
const changed = computed(() => JSON.stringify(levers.value) !== JSON.stringify(today(o)))
function takeMove() {
  levers.value = move.value.levers
  // The button sits below the picture; bring the change into view.
  svg.value.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}
function reset() { levers.value = today(o); picked.value = '' }

// The slider runs to four times the starting price, whoever pays.
const top = computed(() => Math.max(20, 4 * (levers.value.buyer === 'org' ? o.org_price : o.price)))
const slider = computed(() => Math.round((levers.value.price / top.value) * 100))
const money = (n) => `$${n >= 20 || Number.isInteger(n) ? Math.round(n).toLocaleString('en-US') : n.toFixed(2)}`
function setPrice(v) {
  const raw = (v / 100) * top.value
  levers.value = { ...levers.value, price: raw >= 20 ? Math.round(raw) : Math.round(raw * 2) / 2 }
}
function setBuyer(buyer) {
  if (buyer !== levers.value.buyer) levers.value = { ...levers.value, buyer, price: buyer === 'org' ? o.org_price : o.price }
}

const stageOf = (reason) => (reason === 'get' || reason === 'want' ? reason : 'buy')
const worstStage = computed(() => stageOf(result.value.worst))
const stage = computed(() => picked.value || worstStage.value)
const reason = computed(() => {
  if (stage.value === 'notice') return ''
  if (stage.value !== 'buy') return stage.value
  const { lost } = result.value
  return ['price', 'buyer', 'proof'].reduce((a, k) => (lost[k] > lost[a] ? k : a), 'price')
})

const org = computed(() => levers.value.buyer === 'org')
const headline = computed(() => ({
  get: 'People don’t get it yet.',
  want: 'They get it. They don’t need it enough.',
  price: 'People want it. The price stops them.',
  buyer: org.value ? `${o.org_label} can pay. Many people have none behind them.` : 'People want it. Few can buy it.',
  proof: 'People want it. They need proof first.',
}[result.value.worst]))

const why = computed(() => {
  const n = result.value.lost[reason.value]
  const title = {
    '': `${o.people} people see it. This is where everyone starts.`,
    get: `${n} don’t understand it.`,
    want: `${n} are fine with what they have.`,
    price: `${n} find it too expensive.`,
    buyer: org.value ? `${n} don’t belong to anyone who would pay.` : `${n} need someone else to say yes.`,
    proof: `${n} want more proof before paying.`,
  }[reason.value]
  return { title }
})

// The most common kind of person stopped for this reason speaks for the group.
const speaker = computed(() => {
  if (!reason.value) return null
  const count = {}
  result.value.stops.forEach((s, i) => { if (s === reason.value) count[people[i].type] = (count[people[i].type] || 0) + 1 })
  const index = Object.keys(count).sort((a, b) => count[b] - count[a]).find((i) => o.types[i].says)
  return index === undefined ? null : o.types[index]
})

const behaviour = computed(() => {
  const avg = (k) => o.types.reduce((a, t) => a + t[k], 0) / o.types.length
  const social = result.value.stops.filter((s, i) => s === 'proof' && people[i].trait === 'social').length
  const id = {
    get: o.clarity < 6 ? 'clarity' : 'complex',
    want: avg('habit') >= 5 ? 'habit' : 'fit',
    price: !o.price_known ? 'say_do' : levers.value.price <= 10 ? 'free' : 'fair_price',
    buyer: 'committee',
    proof: social * 3 > result.value.lost.proof ? 'peers' : 'risk',
  }[reason.value]
  return library.behaviours.find((b) => b.id === id)
})
const cases = computed(() => library.cases.filter((c) => c.reason === reason.value))

const move = computed(() => bestMove(o, people, levers.value))
const moveLabel = computed(() => ({
  buyer: `Try selling to ${o.org_label.toLowerCase()}`,
  proof: 'Try showing more proof',
  price: `Try ${money(move.value?.levers.price ?? 0)} a month`,
}[move.value?.kind]))
const summary = computed(() => {
  const r = result.value
  return `Of ${r.notice} people, ${r.get} get it, ${r.want} want it and ${r.buy} would buy.`
})

// ---- the picture: at most 100 threads, one per person (or per few people)
const svg = ref(null)
const step = Math.ceil(o.people / 100)
const threads = people.map((_, i) => i).filter((i) => i % step === 0)
const spread = threads.map((i) => { const x = Math.sin(i * 78.2 + 2) * 43758.5; return x - Math.floor(x) })
// People of one type sit together in the data; shuffle so losses thin the whole band.
const row = [...threads.keys()].sort((a, b) => spread[a] - spread[b]).reduce((m, t, i) => { m[t] = i; return m }, [])
let shown = null
let frame = 0

function target(w, h) {
  const n = threads.length
  const X = [0, 1, 2, 3].map((i) => (w * (i + 0.5)) / 4)
  const mid = h * 0.42
  const gap = (h * 0.76) / n
  const { stops, get, want, buy, notice } = result.value
  const width = [1, get / notice, want / notice, buy / notice].map((k) => k * 0.86 + 0.14)
  return threads.map((person, t) => {
    const at = { get: 1, want: 2, '': 9 }[stops[person]] ?? 3
    const y = width.map((k) => mid + (row[t] - n / 2) * gap * k)
    const pts = [y[0]]
    let end = null
    for (let s = 1; s < 4; s++) {
      if (end) { pts.push(...end, ...end, ...end); continue }
      const [x0, x1, m] = [X[s - 1], X[s], (X[s] - X[s - 1]) / 2]
      if (at === s) {
        const ex = x0 + (x1 - x0) * (0.5 + spread[t] * 0.35)
        end = [ex, h * (0.88 + ((spread[t] * 7) % 1) * 0.11)]
        pts.push(x0 + m * 0.8, y[s - 1], ex - m * 0.35, end[1], ...end)
      } else pts.push(x0 + m, y[s - 1], x1 - m, y[s], x1, y[s])
    }
    return [...pts, ...(end || [w, y[3]])]
  })
}

function paint(all) {
  const paths = svg.value.children
  const x0 = svg.value.clientWidth / 8
  all.forEach((p, t) => {
    const stop = result.value.stops[threads[t]]
    const [y, ...c] = p.map((v) => Math.round(v * 10) / 10)
    paths[t].setAttribute('d', `M0 ${y}L${x0} ${y}C${c.slice(0, 6)}C${c.slice(6, 12)}C${c.slice(12, 18)}L${c.slice(18)}`)
    paths[t].setAttribute('class', !stop ? 'on' : stop === result.value.worst ? 'hot' : '')
  })
}

function draw(animate) {
  const el = svg.value
  if (!el?.clientWidth) return
  cancelAnimationFrame(frame)
  const to = target(el.clientWidth, el.clientHeight)
  const from = shown
  if (!animate || !from || matchMedia('(prefers-reduced-motion: reduce)').matches) { shown = to; paint(to); return }
  const start = performance.now()
  const tick = (now) => {
    const u = Math.min(1, (now - start) / 700)
    const e = 1 - (1 - u) ** 3
    shown = to.map((p, i) => p.map((v, j) => from[i][j] + (v - from[i][j]) * e))
    paint(shown)
    if (u < 1) frame = requestAnimationFrame(tick)
  }
  frame = requestAnimationFrame(tick)
}

let resize
onMounted(() => {
  draw(false)
  resize = new ResizeObserver(() => draw(false))
  resize.observe(svg.value)
})
onBeforeUnmount(() => { resize?.disconnect(); cancelAnimationFrame(frame) })

let tracked = false
watch(levers, () => {
  picked.value = ''
  draw(true)
  if (!tracked) { tracked = true; track('outlook_explored') }
}, { flush: 'post' })
</script>

<style scoped>
.ol { max-width: 1200px; margin: 0 auto; padding: var(--space-6); }
.ol-subject { margin: 0 0 var(--space-3); color: var(--ink-3); }
.ol-title { margin: 0; font-family: var(--font-display); font-weight: 600; font-size: clamp(34px, 5vw, 64px); line-height: 1.04; letter-spacing: -0.035em; text-wrap: balance; }
.ol-controls { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-3) var(--space-5); margin-top: var(--space-5); }
button { font: inherit; color: inherit; background: none; border: 0; cursor: pointer; }
.seg { display: inline-flex; background: var(--paper-3); border-radius: var(--radius-pill); }
.seg button { min-height: 44px; padding: 0 var(--space-4); border-radius: var(--radius-pill); font-weight: 500; transition: background var(--dur-base), color var(--dur-base); }
.seg button:hover { color: var(--accent); }
.seg button[aria-pressed=true] { background: var(--accent); color: var(--paper); }
.price { display: flex; align-items: center; gap: var(--space-3); min-height: 44px; }
.price span { white-space: nowrap; font-variant-numeric: tabular-nums; min-width: 9.6em; }
.price input { width: 160px; height: 44px; accent-color: var(--accent); }
.reset { min-height: 44px; text-decoration: underline; text-underline-offset: 4px; }

.ol-fig { display: block; width: 100%; height: clamp(220px, 32vw, 340px); margin-top: var(--space-4); overflow: visible; }
.ol-fig path { fill: none; stroke: var(--thread-off); stroke-width: 1.3; stroke-linecap: round; transition: stroke var(--dur-slow); }
.ol-fig path.on { stroke: var(--accent); stroke-width: 2; }
.ol-fig path.hot { stroke: var(--hot); opacity: 0.6; }

.ol-stages { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin-top: var(--space-2); }
.ol-stages button { min-height: 76px; padding: var(--space-2) 0; border-top: 2px solid var(--rule); color: var(--ink-3); }
.ol-stages button:hover { border-color: var(--accent); }
.ol-stages button[aria-pressed=true] { border-color: var(--ink); color: var(--ink); }
.ol-stages b { display: block; font-size: clamp(26px, 3.2vw, 40px); line-height: 1.1; font-weight: 600; letter-spacing: -0.03em; color: var(--ink); font-variant-numeric: tabular-nums; }
.ol-stages .hot b { color: var(--hot); }

.ol-why { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--space-4) var(--space-7); margin-top: var(--space-5); }
.ol-why h3 { margin: 0; font-size: var(--text-xl); font-weight: 600; letter-spacing: -0.02em; line-height: 1.25; }
blockquote { margin: var(--space-3) 0 0; font-size: var(--text-lg); line-height: 1.4; color: var(--ink-2); }
cite { display: block; margin-top: var(--space-1); font-style: normal; font-size: var(--text-sm); color: var(--ink-3); }
.do { margin: var(--space-1) 0 0; font-size: var(--text-md); line-height: 1.5; color: var(--ink-2); }
.move { display: grid; gap: 2px; padding: var(--space-3) var(--space-5); border-radius: var(--radius-md); background: var(--accent); color: var(--paper); font-weight: 600; text-align: left; }
.move:hover { background: var(--accent-bright); }
.move span { font-weight: 400; }
.ol-more { margin-top: var(--space-5); border-top: 1px solid var(--rule); }
summary { padding: var(--space-4) 0; font-weight: 600; cursor: pointer; }
summary:hover { color: var(--accent); }
.ol-more blockquote { margin: 0 0 var(--space-5); }
dl { margin: 0; max-width: 78ch; }
dl > div { padding: var(--space-3) 0; border-top: 1px solid var(--rule); }
dl > div:first-child { border-top: 0; padding-top: 0; }
dt { font-weight: 600; }
dd { margin: 2px 0 0; line-height: 1.5; color: var(--ink-2); }
dl a { color: var(--ink-3); font-size: var(--text-sm); text-decoration: underline; text-underline-offset: 3px; }
dl a:hover { color: var(--accent); }
dl i { font-style: normal; font-weight: 400; font-size: var(--text-sm); color: var(--ink-3); }
.ol-note { margin: var(--space-3) 0 0; font-size: var(--text-sm); line-height: 1.55; color: var(--ink-3); max-width: 78ch; }

@media (max-width: 767px) {
  .ol { padding: var(--space-5) var(--space-4); }
  .move { width: 100%; }
  .seg { width: 100%; }
  .seg button { flex: 1; padding: 0 var(--space-2); }
  .price { width: 100%; }
  .price input { flex: 1; min-width: 0; }
  .ol-stages button { font-size: var(--text-sm); }
}
</style>
