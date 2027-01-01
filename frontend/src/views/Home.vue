<template>
  <div class="page home">
    <SiteNav />

    <main>
      <section class="hero">
        <h1 class="hero-title">See where your idea could go.</h1>
        <p class="hero-lede">Who’d want it, who’d buy it, and what stops the rest.</p>

        <form class="quick" @submit.prevent="startDraft">
          <label for="quick-pitch" class="sr-only">Your website, a chat, or your pitch</label>
          <textarea
            id="quick-pitch"
            v-model="draft"
            class="quick-input"
            rows="2"
            data-clarity-mask="true"
            placeholder="Your website link, an AI chat, or a few sentences"
          ></textarea>
          <button type="submit" class="btn">Show me</button>
        </form>
        <p class="disclose">
          Free, no signup. Reviewers are AI, not real users.
        </p>
      </section>

      <section id="sample" class="demo" aria-label="A sample outlook you can try">
        <OutlookView :outlook="sample" subject="Try it: AI grading for worksheets" tag="h2" />
      </section>

      <section id="pricing" class="pricing" aria-labelledby="pricing-title">
        <div class="pricing-head">
          <h2 id="pricing-title" class="pricing-title">Pay per review, not per month.</h2>
        </div>

        <div class="rate-card">
          <div
            v-for="plan in PLANS"
            :key="plan.key"
            class="rate"
            :class="{ 'rate-hero': plan.hero }"
            
          >
            <p class="rate-name">{{ plan.name }}</p>
            <p class="rate-qty" :class="{ 'is-word': isNaN(plan.qty) }">{{ plan.qty }}</p>
            <p class="rate-unit">{{ plan.unit }}</p>
            <p class="rate-price">
              {{ plan.price }}
            </p>
            <p v-if="plan.regular" class="rate-launch">First {{ LAUNCH_BUYERS }} buyers. Then {{ plan.regular }}.</p>
            <span class="rate-spacer" aria-hidden="true"></span>
            <router-link v-if="plan.cta" :to="plan.cta" class="rate-cta">Start a free review</router-link>
            <button v-else-if="BILLING_ENABLED" type="button" class="rate-cta rate-buy" :disabled="buying === plan.key" @click="buy(plan.key)">
              {{ buying === plan.key ? 'Opening checkout…' : `Buy ${plan.qty} reviews` }}
            </button>
            <span v-else class="rate-cta is-soon">Coming soon</span>
          </div>

          <p class="pricing-note">Every paid review models 500 people, and can be an Investor or Launch review, with deck upload and PDF.</p>
          <p v-if="BILLING_ENABLED" class="rate-legal">By purchasing you confirm you're 18+ and agree to the <router-link to="/terms">Terms</router-link>.</p>
        </div>
      </section>

    </main>

    <SiteFooter />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import SiteNav from '../components/marketing/SiteNav.vue'
import SiteFooter from '../components/marketing/SiteFooter.vue'
import OutlookView from '../components/swarm/OutlookView.vue'
import { BILLING_ENABLED, session } from '../lib/account'
import { buyPack } from '../api/billing'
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
  { key: 'free', name: 'Free', qty: 'Unlimited', unit: 'small reviews', price: '$0', cta: '/new' },
  { key: 'try', name: 'Try pack', qty: '5', unit: 'full reviews', price: '$5' },
  { key: 'starter', name: 'Starter pack', qty: '20', unit: 'full reviews', price: '$15', regular: '$25' },
  { key: 'sprint', name: 'Sprint pack', qty: '100', unit: 'full reviews', price: '$49', regular: '$82', hero: true },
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


@media (max-width: 767px) {
  .hero { padding: var(--space-7) var(--space-4) var(--space-5); }
  .quick .btn { width: 100%; }
}

/* Pricing: a rate card */
.pricing { max-width: 1200px; margin: 0 auto; padding: var(--space-9) var(--space-6); border-top: 1px solid var(--rule); }
.pricing-title { margin: 0; font-family: var(--font-display); font-weight: 600; font-size: clamp(36px, 4.4vw, 60px); line-height: 1.02; letter-spacing: -0.025em; }
.pricing-note { grid-column: 1 / -1; margin: 0; padding: var(--space-4) var(--space-5); border-top: 1px solid var(--rule); color: var(--ink-2); }

.rate-card {
  margin-top: var(--space-7);
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  border: 1px solid var(--rule-2);
  background: var(--paper);
  box-shadow: 0 30px 60px -44px oklch(20% 0.02 250 / 0.5);
}
.rate { padding: var(--space-6) var(--space-5); display: flex; flex-direction: column; border-left: 1px solid var(--rule); }
.rate-hero { background: var(--accent); color: var(--paper); border-left-color: var(--ink); }
.rate-name { margin: 0; font-size: var(--text-sm); font-weight: 700; }
.rate-qty { overflow-wrap: anywhere; margin: var(--space-4) 0 0; font-family: var(--font-display); font-weight: 600; font-size: clamp(44px, 4.4vw, 64px); line-height: 0.95; letter-spacing: -0.03em; font-variant-numeric: lining-nums; }
/* Words ("Unlimited") at number size overflow the column; keep the same line box so units still align. */
.rate-qty.is-word { font-size: clamp(30px, 2.6vw, 40px); line-height: calc(clamp(44px, 4.4vw, 64px) * 0.95); }
.rate-unit { margin: var(--space-2) 0 0; font-size: var(--text-sm); color: var(--ink-3); min-height: 2.6em; }
.rate-hero .rate-unit { color: oklch(100% 0 0 / 0.68); }
.rate-price { margin: var(--space-5) 0 0; font-size: var(--text-lg); font-weight: 700; font-variant-numeric: tabular-nums; }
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

.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }

@media (max-width: 767px) {
  .pricing { padding-inline: var(--space-4); }
  .rate-card { grid-template-columns: minmax(0, 1fr); }
  .pricing-note { grid-column: 1 / -1; margin: 0; padding: var(--space-4) var(--space-5); border-top: 1px solid var(--rule); color: var(--ink-2); }
  .rate { grid-column: 1 !important; grid-row: auto; border-left: 0; border-top: 1px solid var(--rule); }
}
/* Phone: each plan is one row, not a screen of its own. */
@media (max-width: 767px) {
  .pricing { padding-block: var(--space-8); }
  .rate { display: grid; grid-template-columns: minmax(0, 1fr) auto; column-gap: var(--space-4); padding: var(--space-4); }
  .rate > * { grid-column: 1; margin: 0; }
  .rate-qty, .rate-qty.is-word { font-size: 26px; line-height: 1.2; }
  .rate-unit { min-height: 0; }
  .rate-price { grid-column: 2; grid-row: 1 / 3; text-align: right; }
  .rate-cta { grid-column: 2; grid-row: 3 / 5; align-self: end; }
  .rate-spacer { display: none; }
}
</style>
