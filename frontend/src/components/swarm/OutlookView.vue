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
import { createThreads } from '../../lib/threads'
import './outlook.css'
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
let picture = null

function draw(animate) {
  const { stops, worst, notice, get, want, buy } = result.value
  const mine = threads.map((i) => stops[i])
  picture?.draw({
    at: mine.map((s) => (!s ? 0 : s === 'get' ? 1 : s === 'want' ? 2 : 3)),
    counts: [notice, get, want, buy],
    cls: mine.map((s) => (!s ? 'on' : s === worst ? 'hot' : '')),
  }, animate)
}

let resize
onMounted(() => {
  picture = createThreads(svg.value, threads.length)
  draw(false)
  resize = new ResizeObserver(() => draw(false))
  resize.observe(svg.value)
})
onBeforeUnmount(() => { resize?.disconnect(); picture?.stop() })

let tracked = false
watch(levers, () => {
  picked.value = ''
  draw(true)
  if (!tracked) { tracked = true; track('outlook_explored') }
}, { flush: 'post' })
</script>
