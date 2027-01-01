<template>
  <span class="brand">
    <svg viewBox="8 2 48 60" aria-hidden="true">
      <path v-for="t in THREADS" :key="t.offset" :d="threadPath(t)" :class="t.color" :stroke-width="THREAD_WIDTH" />
    </svg>Swarmie
  </span>
</template>

<script setup>
import { THREADS, THREAD_WIDTH, threadPath } from '../lib/logo'
</script>

<style scoped>
.brand { display: inline-flex; align-items: center; gap: 0.4em; font-family: var(--font-display); font-size: 21px; font-weight: 600; line-height: 1; letter-spacing: -0.035em; color: var(--ink); white-space: nowrap; }
svg { width: 22px; height: 27px; fill: none; stroke-linecap: round; }
.go { stroke: var(--accent); }
.stop { stroke: var(--hot); }
</style>
