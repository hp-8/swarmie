// Regenerates the logo files in /public from src/lib/logo.js. Run after changing the mark:
//   node scripts/logo.mjs        (needs Playwright for the PNGs)
import { writeFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { LOGO_COLORS as C, SMALL_THREADS, SMALL_WIDTH, THREADS, THREAD_WIDTH, threadPath } from '../src/lib/logo.js'

const out = (name) => new URL(`../public/${name}`, import.meta.url)
const lines = (threads, width, colors) => `<g fill="none" stroke-linecap="round" stroke-width="${width}">${threads.map((t) => `<path d="${threadPath(t)}" stroke="${colors[t.color]}"/>`).join('')}</g>`
const onTeal = { go: '#ffffff', stop: '#ff9b82' }

const logo = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="8 2 48 60" role="img" aria-label="Swarmie">${lines(THREADS, THREAD_WIDTH, C)}</svg>\n`
// A solid tile keeps the mark readable on light and dark browser tabs.
const favicon = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -4 72 72"><rect x="-4" y="-4" width="72" height="72" rx="16" fill="${C.go}"/>${lines(SMALL_THREADS, SMALL_WIDTH, onTeal)}</svg>\n`
// Phones and app stores round the corners themselves.
const tile = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-16 -16 96 96"><rect x="-16" y="-16" width="96" height="96" fill="${C.go}"/>${lines(THREADS, THREAD_WIDTH, onTeal)}</svg>`

await writeFile(out('logo.svg'), logo)
await writeFile(out('favicon.svg'), favicon)

const { chromium } = createRequire(import.meta.url)('playwright')
const browser = await chromium.launch()
for (const [name, size] of [['icon.png', 512], ['apple-touch-icon.png', 180]]) {
  const page = await browser.newPage({ viewport: { width: size, height: size } })
  await page.setContent(`<style>body{margin:0}svg{display:block;width:100vw;height:100vh}</style>${tile}`)
  await page.screenshot({ path: out(name).pathname })
}
await browser.close()
