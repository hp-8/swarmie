<template>
  <div class="page home">
    <SiteNav />

    <main>
      <section class="hero">
        <h1 class="hero-title">See where your idea could go.</h1>
        <p class="hero-lede">
          Swarmie works out who would want it, who would buy it and what stops everyone else.
          Then you change the price or the buyer and watch what happens.
        </p>

        <form class="quick" @submit.prevent="startDraft">
          <label for="quick-pitch" class="sr-only">Your website, a chat, or your pitch</label>
          <textarea
            id="quick-pitch"
            v-model="draft"
            class="quick-input"
            rows="2"
            data-clarity-mask="true"
            placeholder="Paste your website link, a ChatGPT or Claude chat, or a few sentences."
          ></textarea>
          <button type="submit" class="btn">Show me</button>
        </form>
        <p class="disclose">
          Free, no signup, about a minute. Reviewers are AI, not real users.
          <AiDisclosure variant="text" label="How this works" />
        </p>
      </section>

      <section id="sample" class="demo" aria-label="A sample outlook you can try">
        <OutlookView :outlook="sample" subject="Try it on a sample idea: AI grading for worksheets" tag="h2" />
      </section>

      <section class="built" aria-labelledby="built-title">
        <h2 id="built-title" class="sec-title">What’s behind the picture</h2>
        <dl>
          <div><dt>People, not averages</dt><dd>Up to 30 kinds of people per idea: users, buyers, the ones who can say no, and the ones who don’t care. Each has a budget, habits and a personality.</dd></div>
          <div><dt>How people really decide</dt><dd>{{ library.behaviours.length }} findings from published research, each with its source and how solid it is. One is in the maths: people overstate what they’d pay by 21% on average, so we correct for it.</dd></div>
          <div><dt>Companies that hit the same wall</dt><dd>{{ library.cases.length }} real cases, in pairs: one that stopped there and one that got past it. They were chosen and sourced in advance, so a review can’t invent one.</dd></div>
        </dl>
        <p class="mcp-line">Already talking it through with an AI? <router-link to="/mcp">Run Swarmie from Claude or ChatGPT</router-link>.</p>
      </section>

      <section id="pricing" class="pricing" aria-labelledby="pricing-title">
        <div class="pricing-head">
          <h2 id="pricing-title" class="pricing-title">Pay per review.<br />Never per month.</h2>
        </div>

        <div class="rate-card">
          <p class="pricing-note">Small reviews are free. A credit gets you one full review.</p>
          <div
            v-for="(plan, i) in PLANS"
            :key="plan.key"
            class="rate"
            :class="{ 'rate-hero': plan.hero }"
            :style="{ gridColumn: i + 2 }"
          >
            <p class="rate-name">{{ plan.name }}</p>
            <p class="rate-qty" :class="{ 'is-word': isNaN(plan.qty) }">{{ plan.qty }}</p>
            <p class="rate-unit">{{ plan.unit }}</p>
            <p class="rate-price">
              {{ plan.price }}
              <span v-if="plan.perReview" class="rate-per">{{ plan.perReview }} per review</span>
            </p>
            <p v-if="plan.regular" class="rate-launch">Launch price for the first {{ LAUNCH_BUYERS }} buyers. {{ plan.regular }} after that, save {{ plan.save }}.</p>
            <span class="rate-spacer" aria-hidden="true"></span>
            <router-link v-if="plan.cta" :to="plan.cta" class="rate-cta">Start a free review</router-link>
            <button v-else-if="BILLING_ENABLED" type="button" class="rate-cta rate-buy" :disabled="buying === plan.key" @click="buy(plan.key)">
              {{ buying === plan.key ? 'Opening checkout…' : `Buy ${plan.qty} reviews` }}
            </button>
            <span v-else class="rate-cta is-soon">Coming soon</span>
          </div>

          <table class="rate-table">
            <caption class="sr-only">What each plan includes</caption>
            <thead>
              <tr><th scope="col">Included</th><th v-for="plan in PLANS" :key="plan.key" scope="col">{{ plan.short }}</th></tr>
            </thead>
            <tbody>
              <tr v-for="row in RATE_ROWS" :key="row.label">
                <th scope="row">{{ row.label }}</th>
                <td v-for="(v, i) in row.cells" :key="i" :class="{ 'is-hero': PLANS[i].hero }">
                  <svg v-if="v === true" class="tick" viewBox="0 0 16 16" aria-label="Included" role="img"><path d="M3 8.5l3 3 7-7" /></svg>
                  <span v-else-if="v === false" class="dash" aria-label="Not included">&ndash;</span>
                  <span v-else>{{ v }}</span>
                </td>
              </tr>
            </tbody>
          </table>
          <p v-if="BILLING_ENABLED" class="rate-legal">By purchasing you confirm you're 18+ and agree to the <router-link to="/terms">Terms</router-link>.</p>
        </div>
      </section>

      <p class="founder">
        Built by <a href="https://harshpatadia.com" target="_blank" rel="noopener">Harsh Patadia</a>, who helps
        founders ship MVPs and sharpen pitches.
      </p>
    </main>

    <SiteFooter />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import AiDisclosure from '../components/AiDisclosure.vue'
import SiteNav from '../components/marketing/SiteNav.vue'
import SiteFooter from '../components/marketing/SiteFooter.vue'
import OutlookView from '../components/swarm/OutlookView.vue'
import { BILLING_ENABLED, session } from '../lib/account'
import { buyPack } from '../api/billing'
import library from '../data/library.json'
import sample from '../data/sampleOutlook.json'

const router = useRouter()
const draft = ref('')
const buying = ref('')

// Signed in: straight to Stripe. Signed out: sign in first, then continue to checkout.
async function buy(pack) {
  if (!session.value) return router.push({ path: '/signin', query: { pack } })
  buying.value = pack
  try {
    await buyPack(pack)
  } catch {
    buying.value = ''
    router.push({ path: '/account', query: { buy: pack } })
  }
}

// Plans shown on the rate card. Pack prices are launch prices: `regular` is the
// price they move to after launch (state it only if you will actually charge it).
// Launch prices hold for this many paying buyers; enforce at checkout (count purchases).
const LAUNCH_BUYERS = 100

const PLANS = [
  { key: 'free', name: 'Free', short: 'Free', qty: 'Unlimited', unit: 'small reviews', price: '$0', cta: '/new' },
  { key: 'try', name: 'Try pack', short: 'Try', qty: '5', unit: 'full reviews', price: '$5', perReview: '$1.00' },
  { key: 'starter', name: 'Starter pack', short: 'Starter', qty: '20', unit: 'full reviews', price: '$15', perReview: '$0.75', regular: '$25', save: '40%' },
  { key: 'sprint', name: 'Sprint pack', short: 'Sprint', qty: '100', unit: 'full reviews', price: '$49', perReview: '$0.49', regular: '$82', save: '40%', hero: true },
]

// What each plan includes, one cell per plan above. true = included, false = not.
const RATE_ROWS = [
  { label: 'People modelled', cells: ['100', '500', '500', '500'] },
  { label: 'Asked in their own words', cells: ['8', '20', '20', '20'] },
  { label: 'Investor and Launch reviews, deck upload', cells: [false, true, true, true] },
  { label: 'PDF export and share card', cells: [false, true, true, true] },
]

// Hand the hero draft to the submission form (which owns consent + validation).
function startDraft() {
  try { sessionStorage.setItem('swarmie:draft', draft.value) } catch { /* storage blocked */ }
  router.push('/new')
}
</script>

<style scoped>
.page { min-height: 100vh; color: var(--ink); background: var(--paper); }


.btn {
  display: inline-flex; align-items: center; justify-content: center;
  font: inherit; font-weight: 700; font-size: var(--text-base);
  padding: 13px 20px; border: 1px solid var(--ink); border-radius: var(--radius-sm);
  background: var(--accent); color: var(--paper); cursor: pointer; white-space: nowrap;
  transition: background var(--dur-fast) var(--ease-out), transform var(--dur-fast) var(--ease-out);
}
.btn:hover { background: var(--accent-bright); }
.btn:active { transform: translateY(1px); }

/* Hero: offer + working form beside a real-shaped memo */
.hero { max-width: 1200px; margin: 0 auto; padding: var(--space-8) var(--space-6) var(--space-6); }
.hero-title { margin: 0; font-family: var(--font-display); font-weight: 600; font-size: clamp(42px, 7vw, 92px); line-height: 1; letter-spacing: -0.045em; text-wrap: balance; }
.hero-lede { margin: var(--space-5) 0 0; font-size: var(--text-lg); line-height: 1.5; color: var(--ink-2); max-width: 56ch; }
.quick { margin-top: var(--space-6); display: flex; flex-wrap: wrap; gap: var(--space-3); max-width: 760px; }
.quick-input { flex: 1 1 320px; min-width: 0; resize: vertical; padding: var(--space-3) var(--space-4); font: inherit; line-height: 1.5; color: var(--ink); background: var(--paper); border: 1px solid var(--rule-2); border-radius: var(--radius-md); }
.quick-input:hover { border-color: var(--ink-4); }
.quick-input:focus { outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.quick .btn { min-height: 52px; }
.disclose { margin: var(--space-3) 0 0; font-size: var(--text-sm); color: var(--ink-3); }

.demo { background: var(--paper-2); border-block: 1px solid var(--rule); padding-block: var(--space-6); }

.built { max-width: 1200px; margin: 0 auto; padding: var(--space-9) var(--space-6); }
.sec-title { margin: 0; font-size: clamp(28px, 3.4vw, 44px); font-weight: 600; letter-spacing: -0.03em; line-height: 1.1; }
.built dl { margin: var(--space-6) 0 0; border-top: 2px solid var(--ink); }
.built dl > div { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 2fr); gap: var(--space-2) var(--space-6); padding: var(--space-5) 0; border-bottom: 1px solid var(--rule); }
.built dt { font-size: var(--text-lg); font-weight: 600; letter-spacing: -0.01em; }
.built dd { margin: 0; line-height: 1.6; color: var(--ink-2); max-width: 62ch; }
.mcp-line { margin: var(--space-6) 0 0; color: var(--ink-2); }
.mcp-line a, .founder a { color: var(--ink); text-decoration: underline; text-underline-offset: 3px; }
.founder { max-width: 1200px; margin: 0 auto; padding: 0 var(--space-6) var(--space-8); color: var(--ink-2); }

@media (max-width: 767px) {
  .hero { padding: var(--space-7) var(--space-4) var(--space-5); }
  .built, .founder { padding-inline: var(--space-4); }
  .built { padding-block: var(--space-8); }
  .built dl > div { grid-template-columns: minmax(0, 1fr); }
  .quick .btn { width: 100%; }
}

/* Pricing: a rate card */
.pricing { max-width: 1200px; margin: 0 auto; padding: var(--space-9) var(--space-6); border-top: 1px solid var(--rule); }
.pricing-title { margin: 0; font-family: var(--font-display); font-weight: 600; font-size: clamp(36px, 4.4vw, 60px); line-height: 1.02; letter-spacing: -0.025em; }
.pricing-note { grid-column: 1; grid-row: 1; align-self: end; margin: 0; padding: var(--space-6) var(--space-5); font-size: var(--text-sm); color: var(--ink-2); line-height: 1.6; }

.rate-card {
  margin-top: var(--space-7);
  display: grid;
  grid-template-columns: minmax(170px, 1fr) repeat(4, minmax(0, 1fr));
  border: 1px solid var(--rule-2);
  background: var(--paper);
  box-shadow: 0 30px 60px -44px oklch(20% 0.02 250 / 0.5);
}
.rate { grid-row: 1; padding: var(--space-6) var(--space-5); display: flex; flex-direction: column; border-left: 1px solid var(--rule); }
.rate-hero { background: var(--accent); color: var(--paper); border-left-color: var(--ink); }
.rate-name { margin: 0; font-size: var(--text-sm); font-weight: 700; }
.rate-qty { overflow-wrap: anywhere; margin: var(--space-4) 0 0; font-family: var(--font-display); font-weight: 600; font-size: clamp(44px, 4.4vw, 64px); line-height: 0.95; letter-spacing: -0.03em; font-variant-numeric: lining-nums; }
/* Words ("Unlimited") at number size overflow the column; keep the same line box so units still align. */
.rate-qty.is-word { font-size: clamp(30px, 2.6vw, 40px); line-height: calc(clamp(44px, 4.4vw, 64px) * 0.95); }
.rate-unit { margin: var(--space-2) 0 0; font-size: var(--text-sm); color: var(--ink-3); min-height: 2.6em; }
.rate-hero .rate-unit { color: oklch(100% 0 0 / 0.68); }
.rate-price { margin: var(--space-5) 0 0; font-size: var(--text-lg); font-weight: 700; font-variant-numeric: tabular-nums; }
.rate-per { display: block; margin-top: 2px; font-size: var(--text-sm); font-weight: 500; color: var(--ink-3); }
.rate-hero .rate-per { color: oklch(100% 0 0 / 0.68); }
.rate-launch { margin: var(--space-2) 0 0; font-size: var(--text-sm); line-height: 1.45; color: var(--ink); font-weight: 600; }
.rate-hero .rate-launch { color: var(--paper); }
.rate-legal { grid-column: 1 / -1; margin: 0; padding: var(--space-3) var(--space-5); border-top: 1px solid var(--rule); font-size: var(--text-sm); color: var(--ink-3); }
/* Pushes every CTA to the card bottom so buttons line up across columns. */
.rate-spacer { flex: 1 0 var(--space-5); }
.rate-cta {
  align-self: stretch;
  text-align: center;
  font-size: var(--text-sm);
  font-weight: 700;
  padding: 11px 14px;
  border-radius: var(--radius-sm);
  background: var(--accent);
  color: var(--paper);
  transition: background var(--dur-fast) var(--ease-out);
}
a.rate-cta:hover, .rate-buy:hover:not(:disabled) { background: var(--accent-bright); }
.rate-buy { font: inherit; font-size: var(--text-sm); font-weight: 700; border: 0; cursor: pointer; }
.rate-hero .rate-buy { background: var(--paper); color: var(--ink); }
.rate-hero .rate-buy:hover:not(:disabled) { background: var(--paper-4); }
.rate-buy:disabled { opacity: 0.7; cursor: wait; }
.rate-cta.is-soon { background: transparent; color: var(--ink-3); border: 1px dashed var(--rule-2); }
.rate-hero .rate-cta.is-soon { color: oklch(100% 0 0 / 0.75); border-color: oklch(100% 0 0 / 0.3); }

.rate-table { grid-column: 1 / -1; grid-row: 2; width: 100%; border-collapse: collapse; font-size: var(--text-sm); table-layout: fixed; }
.rate-table thead { display: none; }
.rate-table th, .rate-table td { padding: var(--space-3) var(--space-5); border-top: 1px solid var(--rule); text-align: left; vertical-align: middle; }
.rate-table tbody th { font-weight: 600; color: var(--ink); width: 20%; }
.rate-table td { border-left: 1px solid var(--rule); color: var(--ink-2); font-variant-numeric: tabular-nums; }
.rate-table td.is-hero { background: oklch(20% 0.008 250 / 0.04); font-weight: 600; color: var(--ink); }
.tick { width: 16px; height: 16px; fill: none; stroke: var(--live); stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; vertical-align: -3px; }
.dash { color: var(--ink-4); }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

@media (max-width: 767px) {
  .pricing { padding-inline: var(--space-4); }
  .rate-card { grid-template-columns: minmax(0, 1fr); }
  .pricing-note { grid-row: auto; }
  .rate { grid-column: 1 !important; grid-row: auto; border-left: 0; border-top: 1px solid var(--rule); }
  .rate-table { border-top: 1px solid var(--rule); }
  .rate-table { grid-row: auto; table-layout: auto; }
  .rate-table thead { display: table-header-group; }
  .rate-table thead th { font-size: var(--text-xs); color: var(--ink-3); font-weight: 600; }
  .rate-table th, .rate-table td { padding: var(--space-3) var(--space-2); }
  .rate-table tbody th { width: auto; }
}
</style>
