<template>
  <section class="ol" aria-label="Ready to raise">
    <p class="ol-subject">{{ `Ready to raise? ${subject}`.trim() }}</p>
    <component :is="tag" class="ol-title" aria-live="polite">{{ headline }}</component>

    <div class="ol-controls" role="group" aria-label="Try a different raise">
      <label class="price">
        <span>Raising <b>{{ money(amount) }}</b></span>
        <input type="range" min="0" :max="AMOUNTS.length - 1" :value="AMOUNTS.indexOf(amount)" :aria-valuetext="money(amount)" @input="amount = AMOUNTS[$event.target.value]">
      </label>
      <div class="seg" role="group" aria-label="What you have today">
        <button v-for="(label, i) in TRACTION" :key="label" type="button" :aria-pressed="traction === i" @click="traction = i">{{ label }}</button>
      </div>
      <button v-if="changed" type="button" class="reset" @click="reset">Back to today</button>
    </div>

    <svg ref="svg" class="ol-fig" role="img" :aria-label="summary" @click="picked = picture.nearest($event)"><path v-for="k in v.kinds" :key="k.id" /></svg>

    <div class="ol-stages">
      <div v-for="(s, i) in STAGES" :key="s.key" :class="{ hot: i === STAGE_OF[worst] }"><b>{{ result[s.key] }}</b>{{ s.label }}</div>
    </div>
    <p class="who" aria-live="polite">
      <template v-if="picked === null">{{ v.kinds.length }} kinds of investor. Tap a thread to hear one.</template>
      <template v-else><b>{{ v.kinds[picked].name }}</b> {{ fate }} <template v-if="v.kinds[picked].worry">“{{ v.kinds[picked].worry }}”</template></template>
    </p>

    <div class="ol-why" aria-live="polite">
      <div>
        <h3>{{ problem.title }}</h3>
        <p class="do">{{ problem.fix }}</p>
        <p v-if="move && move.what !== worst && v.fixes[move.what]" class="do"><b>Biggest win:</b> {{ v.fixes[move.what] }}</p>
      </div>
      <button v-if="move" type="button" class="move" @click="takeMove">{{ MOVES[move.what] }}<span>{{ move.want }} would want in, not {{ result.want }}</span></button>
    </div>

    <details class="ol-more">
      <summary>Who fits you right now</summary>
      <dl v-if="fits.length"><div v-for="g in fits" :key="g.name"><dt>{{ g.name }}</dt><dd>{{ g.kinds.join(', ') }}</dd></div></dl>
      <p v-else class="empty">Nobody on this list yet. Ask for less, or come back after the next milestone.</p>
    </details>
    <details class="ol-more">
      <summary>Hard questions to be ready for</summary>
      <ol><li v-for="q in v.questions" :key="q">{{ q }}</li></ol>
    </details>
    <slot />
    <details class="ol-more">
      <summary>Where the numbers come from</summary>
      <dl><div v-for="s in v.sources" :key="s.url"><dt>{{ s.fact }}</dt><dd><a :href="s.url" target="_blank" rel="noopener">{{ s.source }}</a></dd></div></dl>
      <p class="ol-note">US market, checked {{ checked }}. We set the round sizes around these figures. Nobody publishes how much progress each kind of investor wants, so that part is our judgement. AI scored the pitch on team, market and edge.</p>
    </details>
    <p class="ol-note">
      {{ v.sample ? 'Sample numbers. ' : '' }}Readiness, not your chance of getting funded. AI can’t judge trust or who introduced you.{{ v.amount_known ? '' : ' Your pitch had no amount, so we started at $1M.' }}
    </p>
  </section>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { AMOUNTS, bestMove, improve, run } from '../../lib/raise'
import { createThreads } from '../../lib/threads'
import { track } from '../../lib/thirdParty'
import './outlook.css'

const props = defineProps({
  data: { type: Object, required: true },
  subject: { type: String, default: '' },
  tag: { type: String, default: 'h1' },
})

const STAGES = [{ key: 'open', label: 'Open it' }, { key: 'meet', label: 'Take a meeting' }, { key: 'look', label: 'Look deeper' }, { key: 'want', label: 'Want in' }]
const STAGE_OF = { fit: 1, small: 1, big: 1, traction: 2, team: 3, market: 3, edge: 3 }
const TRACTION = ['Idea', 'Users', 'First sales', 'Growing sales']
const MOVES = { traction: 'Reach the next milestone', team: 'Show a stronger team', market: 'Show a clearer market', edge: 'Show why you win' }

const v = ref(props.data) // replaced, never mutated, when an improvement is tried
const amount = ref(props.data.amount)
const traction = ref(props.data.traction)
const picked = ref(null)
const result = computed(() => run(v.value, amount.value, traction.value))
const changed = computed(() => v.value !== props.data || amount.value !== props.data.amount || traction.value !== props.data.traction)
function reset() { v.value = props.data; amount.value = props.data.amount; traction.value = props.data.traction }

const money = (k) => (k >= 1000 ? `$${k / 1000}M` : `$${k}k`)
// Wrong field is nobody's problem to fix, so it is never the headline.
const worst = computed(() => ['small', 'big', 'traction', 'team', 'market', 'edge'].reduce((a, r) => (result.value.lost[r] > result.value.lost[a] ? r : a), 'big'))

const headline = computed(() => {
  const { want, open } = result.value
  if (want >= open / 2) return 'Worth asking now.'
  return {
    small: 'Too small for most funds.',
    big: 'The round is too big for most of them.',
    traction: 'They want to see more first.',
    team: 'They need to believe in the team.',
    market: 'They aren’t sure about the market.',
    edge: 'They don’t see why you win yet.',
  }[worst.value]
})
const problem = computed(() => {
  const n = result.value.lost[worst.value]
  const fixes = v.value.fixes
  return {
    small: { title: `${n} only join bigger rounds.`, fix: 'That can be fine. Spend your time with angels and accelerators.' },
    big: { title: `${n} never join rounds this big.`, fix: 'Ask for less now, or go to the few funds that do.' },
    traction: { title: `${n} want more progress first.`, fix: fixes.traction },
    team: { title: `${n} aren’t sure about the team.`, fix: fixes.team },
    market: { title: `${n} aren’t sure about the market.`, fix: fixes.market },
    edge: { title: `${n} don’t see why you win.`, fix: fixes.edge },
  }[worst.value]
})
const fate = computed(() => ({
  '': 'would want in.', fit: 'doesn’t invest in this.', small: 'joins bigger rounds.', big: 'joins smaller rounds.', traction: 'wants more progress first.',
  team: 'stops at the team.', market: 'stops at the market.', edge: 'stops at why you win.',
}[result.value.stops[picked.value]]))
const fits = computed(() => {
  const groups = {}
  v.value.kinds.forEach((k, i) => { if (!result.value.stops[i]) (groups[k.group] ||= []).push(k.name) })
  return Object.entries(groups).map(([name, kinds]) => ({ name, kinds }))
})
const checked = computed(() => new Date(`${v.value.checked}-15T00:00:00`).toLocaleDateString('en-US', { month: 'long', year: 'numeric' }))
const summary = computed(() => `Of ${result.value.open} kinds of investor, ${result.value.meet} would take a meeting and ${result.value.want} would want in.`)

const move = computed(() => bestMove(v.value, amount.value, traction.value))
function takeMove() {
  const next = improve(v.value, traction.value, move.value.what)
  v.value = next.v
  traction.value = next.traction
  svg.value.scrollIntoView({ block: 'center', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
}

const svg = ref(null)
let picture = null
let resize
function draw(animate) {
  const { stops, open, meet, look, want } = result.value
  picture?.draw({
    at: stops.map((s) => (s ? STAGE_OF[s] : 0)),
    counts: [open, meet, look, want],
    cls: stops.map((s, i) => `${!s ? 'on' : s === worst.value ? 'hot' : ''}${i === picked.value ? ' pick' : ''}`),
  }, animate)
}
onMounted(() => {
  picture = createThreads(svg.value, v.value.kinds.length)
  draw(false)
  resize = new ResizeObserver(() => draw(false))
  resize.observe(svg.value)
})
onBeforeUnmount(() => { resize?.disconnect(); picture?.stop() })
watch(picked, () => draw(false), { flush: 'post' })
let tracked = false
watch([v, amount, traction], () => {
  draw(true)
  if (!tracked) { tracked = true; track('raise_explored') }
}, { flush: 'post' })
</script>

<style scoped>
.ol-fig { cursor: pointer; }
.ol-fig path { stroke-width: 2.2; }
.ol-fig path.on { stroke-width: 3; }
.ol-fig path.pick { stroke: var(--ink); stroke-width: 5; opacity: 1; }
.ol-stages > div { padding: var(--space-2) 0; border-top: 2px solid var(--rule); color: var(--ink-3); text-align: center; }
.who { margin: var(--space-3) 0 0; min-height: 3em; color: var(--ink-3); }
.who b { color: var(--ink); font-weight: 600; }
ol { margin: 0; padding: 0 0 var(--space-5) var(--space-5); display: grid; gap: var(--space-3); max-width: 70ch; line-height: 1.5; }
.empty { margin: 0; padding-bottom: var(--space-4); }
@media (max-width: 767px) { .ol-stages > div { font-size: var(--text-sm); } }
</style>
