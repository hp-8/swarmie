<template>
  <div class="page">
    <SiteNav />
    <main class="mcp">
      <h1 class="title">Review your startup without leaving the chat.</h1>
      <p class="lede">
        Connect Swarmie to your AI assistant. It sends your idea to a panel of AI reviewers, brings
        back the decision memo, and lets you question any reviewer.
      </p>

      <div class="url">
        <code>{{ URL }}</code>
        <button type="button" class="btn" @click="copy">{{ copied ? 'Copied' : 'Copy URL' }}</button>
      </div>
      <p class="cost">
        Your first Validate review, with up to 20 reviewers, is free. After that each review uses one
        credit, and <router-link :to="{ path: '/', hash: '#pricing' }">packs start at $5</router-link>.
      </p>

      <section>
        <h2>Set it up</h2>
        <dl class="setup">
          <div><dt>Claude</dt><dd>In Settings, open Connectors, add a custom connector and paste the URL.</dd></div>
          <div><dt>Claude Code</dt><dd><code>claude mcp add --transport http swarmie {{ URL }}</code></dd></div>
          <div><dt>ChatGPT</dt><dd>Turn on developer mode in the connector settings, then create a connector with the URL and OAuth sign-in. Not every plan has this.</dd></div>
          <div><dt>Cursor and others</dt><dd>Add a remote (HTTP) MCP server with the URL.</dd></div>
        </dl>
        <p class="after">You'll be asked to sign in to Swarmie once.</p>
      </section>

      <section>
        <h2>Then ask</h2>
        <ul class="prompts">
          <li>Have Swarmie review the idea we just discussed.</li>
          <li>Run a Swarmie review of mywebsite.com and give me the top three objections.</li>
          <li>Ask the most skeptical reviewer what would change their mind.</li>
        </ul>
      </section>

      <p class="disclose">Reviewers are AI agents, not real users. Use the memo to decide what to ask real people.</p>
    </main>
    <SiteFooter />
  </div>
</template>

<script setup>
import { ref } from 'vue'
import SiteNav from '../components/marketing/SiteNav.vue'
import SiteFooter from '../components/marketing/SiteFooter.vue'
import { track } from '../lib/thirdParty'

const URL = 'https://mcp.swarmie.harshpatadia.com/mcp'
const copied = ref(false)

async function copy() {
  try {
    await navigator.clipboard.writeText(URL)
    copied.value = true
    track('mcp_url_copy')
  } catch { /* clipboard blocked: the URL is selectable */ }
}
</script>

<style scoped>
.mcp { max-width: 820px; margin: 0 auto; padding: var(--space-8) var(--space-6); }
.title { margin: 0; font-family: var(--font-display); font-weight: 600; font-size: clamp(36px, 5vw, 60px); line-height: 1.05; letter-spacing: -0.025em; text-wrap: balance; }
.lede { margin: var(--space-5) 0 0; font-size: var(--text-md); line-height: 1.6; color: var(--ink-2); max-width: 58ch; }
.url { margin-top: var(--space-6); display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-3); }
code { font-family: var(--font-mono); font-size: var(--text-sm); overflow-wrap: anywhere; }
.url code { flex: 1 1 320px; min-width: 0; padding: var(--space-3) var(--space-4); border: 1px solid var(--rule-2); border-radius: var(--radius-sm); }
.btn { font: inherit; font-weight: 700; padding: 13px 20px; border: 0; border-radius: var(--radius-sm); background: var(--accent); color: var(--paper); cursor: pointer; }
.btn:hover { background: var(--accent-bright); }
.cost, .after, .disclose { margin: var(--space-3) 0 0; font-size: var(--text-sm); line-height: 1.55; color: var(--ink-3); }
.cost a { text-decoration: underline; text-underline-offset: 3px; color: var(--ink); }
section { margin-top: var(--space-7); }
h2 { margin: 0; font-size: var(--text-xl); font-weight: 700; letter-spacing: -0.015em; }
.setup { margin: var(--space-4) 0 0; border-top: 2px solid var(--ink); }
.setup > div { display: grid; grid-template-columns: 160px minmax(0, 1fr); gap: var(--space-4); padding: var(--space-4) 0; border-bottom: 1px solid var(--rule); }
.setup dt { font-weight: 700; }
.setup dd { margin: 0; line-height: 1.55; color: var(--ink-2); }
.prompts { margin: var(--space-4) 0 0; padding: 0; list-style: none; display: grid; gap: var(--space-3); font-family: var(--font-display); font-size: var(--text-md); line-height: 1.5; }
.disclose { margin-top: var(--space-7); }
@media (max-width: 767px) {
  .mcp { padding: var(--space-7) var(--space-4); }
  .setup > div { grid-template-columns: minmax(0, 1fr); gap: var(--space-1); }
}
</style>
