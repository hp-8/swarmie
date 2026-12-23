// Runs after `vite build`. Writes real HTML for the public pages, because most AI
// crawlers don't run JavaScript and would otherwise read an empty <div>.
//
//   dist/index.html, dist/<page>/index.html   public pages, content included
//   dist/app.html                             empty shell for app routes (/run, /result, ...)
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { build } from 'vite'

const root = fileURLToPath(new URL('..', import.meta.url))
const dist = path.join(root, 'dist')
const ssrOut = path.join(root, 'node_modules/.prerender')

// Pages render signed out; a live Supabase client has no place in a build.
process.env.VITE_SUPABASE_URL = ''
await build({
  root,
  logLevel: 'warn',
  build: { ssr: 'src/entry-prerender.js', outDir: ssrOut, emptyOutDir: true, copyPublicDir: false, rollupOptions: { output: { manualChunks: undefined } } },
})
const { render, PAGES, SITE } = await import(pathToFileURL(path.join(ssrOut, 'entry-prerender.js')).href)

const template = await readFile(path.join(dist, 'index.html'), 'utf8')
const manifest = JSON.parse(await readFile(path.join(dist, '.vite/manifest.json'), 'utf8'))
const views = { '/new': 'swarm/PitchInput', '/mcp': 'Mcp', '/roasts': 'Roasts', '/terms': 'legal/Terms', '/privacy': 'legal/Privacy' }

function replace(html, pattern, value) {
  if (!pattern.test(html)) throw new Error(`prerender: ${pattern} not found in index.html`)
  return html.replace(pattern, () => value)
}

// CSS of a lazily loaded page, which otherwise arrives only with its script.
function cssFor(key, seen = new Set()) {
  if (seen.has(key)) return []
  seen.add(key)
  const chunk = manifest[key]
  if (!chunk) throw new Error(`prerender: ${key} not in manifest`)
  return [...(chunk.css || []), ...(chunk.imports || []).flatMap((k) => cssFor(k, seen))]
}

const attr = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;')

const shell = replace(template, /<link rel="canonical"[^>]*>/, '<meta name="robots" content="noindex" />')
await writeFile(path.join(dist, 'app.html'), shell)

for (const [route, { title, description }] of Object.entries(PAGES)) {
  const body = await render(route)
  if (body.length < 1000) throw new Error(`prerender: ${route} came out nearly empty`)
  let html = replace(template, /<title>[^<]*<\/title>/, `<title>${attr(title)}</title>`)
  for (const name of ['og:title', 'twitter:title', 'description', 'og:description', 'twitter:description', 'og:url']) {
    const value = name.endsWith('title') ? title : name === 'og:url' ? SITE + route : description
    const key = name.startsWith('og:') ? 'property' : 'name'
    html = replace(html, new RegExp(`<meta ${key}="${name}"[^>]*>`), `<meta ${key}="${name}" content="${attr(value)}" />`)
  }
  html = replace(html, /<link rel="canonical"[^>]*>/, `<link rel="canonical" href="${SITE}${route}" />`)
  if (views[route]) {
    const links = [...new Set(cssFor(`src/views/${views[route]}.vue`))]
      .filter((f) => !html.includes(f))
      .map((f) => `<link rel="stylesheet" crossorigin href="/${f}">`)
    html = replace(html, /<\/head>/, `${links.join('')}</head>`)
  }
  html = replace(html, /<div id="app"><\/div>/, `<div id="app">${body}</div>`)
  const file = path.join(dist, route, 'index.html')
  await mkdir(path.dirname(file), { recursive: true })
  await writeFile(file, html)
}

await rm(path.join(dist, '.vite'), { recursive: true })
await rm(ssrOut, { recursive: true })
console.log(`prerendered ${Object.keys(PAGES).length} pages`)
process.exit(0) // some imported libraries leave timers running
